"""英語版：Obsidian の 番組メタデータ.md と MP3 から shows/en/episodes.json を作る。元のファイルは読むだけ"""
import json, re, subprocess, sys
from email.utils import parsedate_to_datetime
from xml.etree import ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path
SRC = Path.home() / 'Library/Mobile Documents/iCloud~md~obsidian/Documents/Output/Spotify配信/English'
HERE = Path(__file__).parent
JST = timezone(timedelta(hours=9))
FIRST, DAYS = datetime.fromisoformat(sys.argv[1]).replace(hour=18, tzinfo=JST), (1, 4)  # まだ出していない回は、この日から火・金に1本ずつ

def level(src, out):
    """音量を配信の目安（-16 LUFS、ピーク -1.5 dB）にそろえた写しを作る。1回目で量り、2回目で合わせる"""
    base = 'loudnorm=I=-16:TP=-1.5:LRA=11'
    log = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(src), '-af', base + ':print_format=json', '-f', 'null', '-'], capture_output=True, text=True, check=True).stderr
    m = json.loads(log[log.rindex('{'):log.rindex('}') + 1])
    af = f"{base}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"
    tmp = out.with_suffix('.tmp.mp3')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(src), '-af', af, '-ar', '44100', '-b:a', '128k', '-map_metadata', '-1', str(tmp)], check=True)
    tmp.replace(out)

md = (SRC / '番組メタデータ.md').read_text(encoding='utf-8')
files = {m[1]: m[0] for m in re.findall(r'`((s\de\d\d)_\w+\.mp3)`', md)}
desc = {f's{s}e{int(e):02d}': (t.strip(), d.strip()) for s, e, t, d in re.findall(r'\*\*S(\d)E(\d+) — (.+?)\*\*\n```\n(.*?)\n```', md, re.S)}
# もう配信した回は、今の番組の識別番号と公開日を引き継ぐ（変えると、同じ回が二重に届く）
IT = '{http://www.itunes.com/dtds/podcast-1.0.dtd}'
old = {}
for i in ET.parse(HERE / 'shows/en/old_feed_2026-12-12.xml').getroot().iter('item'):
    key = f"s{i.findtext(IT + 'season')}e{int(i.findtext(IT + 'episode')):02d}"
    assert key not in old, key
    old[key] = (i.findtext('guid'), parsedate_to_datetime(i.findtext('pubDate')).isoformat(), i.findtext('title'))
eps, when = [], None
for key in sorted(files):
    f = SRC / f'season{key[1]}/output/{files[key]}'
    if not f.exists():
        print('音声がまだ:', key); continue
    title, text = desc[key]
    out = HERE / 'audio/en' / f.name
    if not out.exists() or out.stat().st_mtime < f.stat().st_mtime: level(f, out)
    sec = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(out)]))
    if key in old:
        guid, pub, was = old[key]
        if was != title: print(f'題名を直す {key}: {was} → {title}')
    else:
        when = when + timedelta(days=1) if when else FIRST
        while when.weekday() not in DAYS: when += timedelta(days=1)
        guid, pub = f'manabi-map-en-{key}', when.isoformat()
    eps.append(dict(guid=guid, season=int(key[1]), episode=int(key[3:]), title=title, description=text, file=f.name, bytes=out.stat().st_size, seconds=round(sec), published=pub))
(HERE / 'shows/en/episodes.json').write_text(json.dumps(eps, ensure_ascii=False, indent=1), encoding='utf-8')
assert len({e['guid'] for e in eps}) == len(eps) and set(old) <= {f"s{e['season']}e{e['episode']:02d}" for e in eps}, '引き継げない回がある'
print(len(eps), '本（うち引き継ぎ', len(old), '本）')
