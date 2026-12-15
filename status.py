"""3番組の今の様子を点検する（見るだけ）：python3 status.py"""
import json, os, re, ssl, urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree as ET
HERE, NOW = Path(__file__).parent, datetime.now(timezone.utc)
OLD = {'ja': '1123d3278', 'en': '116ebc668', 'fr': '116edeccc'}
NAME = {'ja': '日本語版', 'en': '英語版', 'fr': 'フランス語版'}

# Mac の Python は証明書の束を持たないことがあるので、Mac 標準の束（/etc/ssl/cert.pem）を使う
CA = ssl.create_default_context(cafile='/etc/ssl/cert.pem') if os.path.exists('/etc/ssl/cert.pem') else ssl.create_default_context()

def get(url):
    r = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Cache-Control': 'no-cache'}), timeout=40, context=CA)
    return r.geturl(), ET.fromstring(r.read()).findall('.//item')

for l in OLD:
    f = HERE / f'shows/{l}/episodes.json'
    if not f.exists(): print(f'\n■ {NAME[l]}：準備中'); continue
    eps, show = json.loads(f.read_text('utf-8')), json.loads((HERE / f'shows/{l}/show.json').read_text('utf-8'))
    artf = HERE / f'shows/{l}/art.json'; art = json.loads(artf.read_text()) if artf.exists() else {}
    at = lambda e: datetime.fromisoformat(e['published'])
    due, rest = [e for e in eps if at(e) <= NOW], sorted((e for e in eps if at(e) > NOW), key=at)
    print(f"\n■ {NAME[l]}「{show['title']}」 公開日が来た回 {len(due)}本、これから {len(rest)}本")
    if rest: print(f"  次：{rest[0]['published'][:16]} S{rest[0]['season']}E{rest[0]['episode']} {rest[0]['title']}\n  最後：{rest[-1]['published'][:10]}（あと{(at(rest[-1]) - NOW).days}日分）")
    if not rest or (at(rest[-1]) - NOW).days < 14: print('  ⚠ 残りが2週間分を切っています')
    warn = [f"番組の表紙のまま（専用ジャケットなし）：{len(x)}本 S{x[0]['season']}E{x[0]['episode']}〜" for x in [[e for e in rest if e['guid'] not in art]] if x]
    warn += [f'同じ題名が{n}本：{t}' for t, n in Counter(e['title'] for e in eps).items() if n > 1]
    for s in sorted({e['season'] for e in eps}):
        have = {e['episode'] for e in eps if e['season'] == s}; gap = set(range(1, max(have) + 1)) - have
        if gap: warn.append(f'番号の抜け S{s}：{sorted(gap)}')
    try:
        url, items = get(f'https://anchor.fm/s/{OLD[l]}/podcast/rss?x={int(NOW.timestamp())}'); moved = 'github.io' in url
        print('  引っ越し：' + ('済み（転送が有効）' if moved else 'まだ（今の番組は Spotify 側）'))
        if not moved:
            new = {i.findtext('guid') for i in items} - {e['guid'] for e in eps}
            if new: warn.append(f'今の番組に、まだ取り込んでいない回が{len(new)}本ある：' + '、'.join(i.findtext('title') for i in items if i.findtext('guid') in new))
    except Exception as e: warn.append(f'今の番組を読めませんでした：{e}')
    try:
        _, items = get(f"{show['base']}{l}/feed.xml"); live = {i.findtext('guid') for i in items}; late = [e for e in due if e['guid'] not in live]
        print(f'  公開中の配信リスト：{len(items)}本')
        if late: warn.append(f"公開日が来たのに出ていない：{'、'.join(e['title'] for e in late)}（自動の公開は毎日7時すぎと18時すぎ）")
    except Exception as e: print(f'  公開中の配信リスト：まだ読めません（{e}）')
    for w in warn: print('  ⚠ ' + w)
    if not warn: print('  気になる点はありません')
