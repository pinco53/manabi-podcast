"""公開中の配信リストを外から点検する（見るだけ）：python3 check_live.py fr|ja|en"""
import sys, urllib.request as u
from concurrent.futures import ThreadPoolExecutor
from xml.etree import ElementTree as ET
L = sys.argv[1]; IMG = '{http://www.itunes.com/dtds/podcast-1.0.dtd}image'
get = lambda x, **k: u.urlopen(u.Request(x, headers={'User-Agent': 'Mozilla/5.0', **k.pop('h', {})}, **k), timeout=60)
c = ET.fromstring(get(f'https://pinco53.github.io/manabi-podcast/{L}/feed.xml').read()).find('channel'); items = c.findall('item')
def ok(i):
    try:
        e = i.find('enclosure'); h = get(e.get('url'), method='HEAD'); p = get(e.get('url'), h={'Range': 'bytes=0-99'})
        pic = i.find(IMG); good = pic is None or get(pic.get('href'), method='HEAD').headers['content-type'] == 'image/jpeg'
        return good and h.headers['content-length'] == e.get('length') and h.headers['content-type'] in ('audio/mpeg', 'audio/mp3') and p.status == 206
    except Exception as x: return print(i.findtext('title'), x)
with ThreadPoolExecutor(8) as ex: r = list(ex.map(ok, items))
print(L, c.findtext('title'), len(items), '本、うち音声と絵が正しいもの', sum(map(bool, r)), '本。番組の表紙', get(c.find(IMG).get('href'), method='HEAD').status)
