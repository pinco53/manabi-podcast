"""配信リスト（RSS）を作る。python3 build_feed.py en [--now 2027-01-01T00:00:00+09:00]
公開日が来た回だけを public/ に入れる。公開日前の回は、音声もリストも出さない"""
import json, shutil, sys
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from xml.etree import ElementTree as ET
HERE = Path(__file__).parent
IT, ATOM = 'http://www.itunes.com/dtds/podcast-1.0.dtd', 'http://www.w3.org/2005/Atom'
ET.register_namespace('itunes', IT); ET.register_namespace('atom', ATOM)

def build(name, now):
    show = json.loads((HERE / f'shows/{name}/show.json').read_text('utf-8'))
    eps = json.loads((HERE / f'shows/{name}/episodes.json').read_text('utf-8'))
    art_file = HERE / f'shows/{name}/art.json'; art = json.loads(art_file.read_text()) if art_file.exists() else {}  # 1話ごとのジャケット（識別番号 → 画像）
    out = HERE / 'public' / name; out.mkdir(parents=True, exist_ok=True)
    due = [e for e in eps if datetime.fromisoformat(e['published']) <= now]
    rss = ET.Element('rss', version='2.0'); ch = ET.SubElement(rss, 'channel')
    def add(p, tag, text=None, **a):
        x = ET.SubElement(p, tag, a); x.text = text; return x
    add(ch, 'title', show['title']); add(ch, 'link', show['link']); add(ch, 'description', show['description']); add(ch, 'language', show['language'])
    add(ch, f'{{{ATOM}}}link', href=f"{show['base']}{name}/feed.xml", rel='self', type='application/rss+xml')
    if due: add(ch, 'lastBuildDate', format_datetime(datetime.fromisoformat(max(e['published'] for e in due)).astimezone(timezone.utc)))
    add(ch, f'{{{IT}}}author', show['author']); add(ch, f'{{{IT}}}explicit', 'false'); add(ch, f'{{{IT}}}type', show.get('type', 'episodic'))
    add(ch, f'{{{IT}}}image', href=show['base'] + show['cover'])
    for c, sub in show['categories']:
        x = add(ch, f'{{{IT}}}category'); x.set('text', c)
        if sub: add(x, f'{{{IT}}}category').set('text', sub)
    if show['email']:
        o = add(ch, f'{{{IT}}}owner'); add(o, f'{{{IT}}}name', show['author']); add(o, f'{{{IT}}}email', show['email'])
    keep = {'feed.xml', Path(show['cover']).name}
    for e in sorted(due, key=lambda e: e['published'], reverse=True):
        i = add(ch, 'item')
        add(i, 'title', e['title']); add(i, 'description', e['description']); add(i, 'guid', e['guid'], isPermaLink='false')
        add(i, 'pubDate', format_datetime(datetime.fromisoformat(e['published']).astimezone(timezone.utc)))
        add(i, 'enclosure', url=(show.get('audio_base') or f"{show['base']}{name}/") + e['file'], length=str(e['bytes']), type='audio/mpeg')
        add(i, f'{{{IT}}}duration', str(e['seconds'])); add(i, f'{{{IT}}}season', str(e['season'])); add(i, f'{{{IT}}}episode', str(e['episode']))
        add(i, f'{{{IT}}}episodeType', 'full'); add(i, f'{{{IT}}}explicit', 'false')
        if e['guid'] in art:
            pic = art[e['guid']]; add(i, f'{{{IT}}}image', href=f"{show['base']}{name}/{pic}"); keep.add(pic); shutil.copy2(HERE / 'shows' / name / 'art' / pic, out / pic)
        src = HERE / 'audio' / name / e['file']
        if show.get('audio_base') and not src.exists(): continue  # 音声は別の置き場所（自動の公開のときは手元にない）
        assert src.stat().st_size == e['bytes'], f"大きさが違う: {e['file']}"
        if show.get('audio_base'): continue
        keep.add(e['file'])
        if not (out / e['file']).exists(): shutil.copy2(src, out / e['file'])
    for f in out.iterdir():
        if f.name not in keep: f.unlink()  # public/ は作り直せる出力なので、古いものは外す
    ET.indent(rss); ET.ElementTree(rss).write(out / 'feed.xml', encoding='utf-8', xml_declaration=True)
    cover = HERE / 'shows' / name / 'cover.jpg'
    if cover.exists(): shutil.copy2(cover, out / 'cover.jpg')
    miss = [t for t, ok in (('登録用メールアドレス', show['email']), ('番組の表紙画像', cover.exists())) if not ok]
    print(f"{name}: {len(due)}/{len(eps)}本を公開{'。まだないもの: ' + '、'.join(miss) if miss else ''}")
    return miss

if __name__ == '__main__':
    now = datetime.fromisoformat(sys.argv[sys.argv.index('--now') + 1]) if '--now' in sys.argv else datetime.now(timezone.utc)
    miss = build(sys.argv[1], now)
    if '--strict' in sys.argv and miss: sys.exit(1)
