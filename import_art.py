"""1話ごとのジャケットを、今の番組から引き継ぐ：python3 import_art.py en|fr|ja
shows/<言語>/art/ に写しを置き、art.json に「識別番号 → 画像」を書く。書いていない回は番組の表紙になる"""
import hashlib, json, re, subprocess, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from xml.etree import ElementTree as ET
HERE, L = Path(__file__).parent, sys.argv[1]
IMG = '{http://www.itunes.com/dtds/podcast-1.0.dtd}image'
c = ET.parse(HERE / f'shows/{L}/old_feed_2026-12-12.xml').getroot().find('channel')
art = HERE / f'shows/{L}/art'; art.mkdir(exist_ok=True)
def get(i):
    url = i.find(IMG).get('href')
    if url == c.find(IMG).get('href'): return None
    f = art / (hashlib.sha1(url.encode()).hexdigest()[:12] + '.jpg')
    if not f.exists():
        raw = f.with_suffix('.download')
        raw.write_bytes(urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read())
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'image2pipe', '-i', str(raw), '-vf', "scale='min(1500,iw)':-2", '-q:v', '3', str(f)], check=True); raw.unlink()
    return i.findtext('guid'), f.name
with ThreadPoolExecutor(6) as ex: m = dict(x for x in ex.map(get, c.findall('item')) if x)
out = HERE / f'shows/{L}/art.json'
if out.exists(): m = {**m, **json.loads(out.read_text())}  # あとで決め直した絵を優先する
# これから出す回は、同じまとまり（日本語版は部、ほかはシーズン）で、すぐ前の回と同じ絵にする。新しいまとまりは空けておく
group = lambda e: (re.search(r'第\d+部', e['title']) or [None])[0] if L == 'ja' else e['season']
last = {}
for e in json.loads((HERE / f'shows/{L}/episodes.json').read_text('utf-8')):
    g = group(e)
    if e['guid'] in m: last[g] = m[e['guid']]
    elif g in last and e['guid'].startswith('manabi-map-'): m[e['guid']] = last[g]
out.write_text(json.dumps(m, indent=1))
print(L, len(m), '枚')
