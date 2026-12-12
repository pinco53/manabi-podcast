"""引っ越し前の照合（見るだけ）：python3 compare.py fr|ja。今の番組と、手元で作った public/<言語>/feed.xml を比べる"""
import sys, urllib.request
from email.utils import parsedate_to_datetime as day
from xml.etree import ElementTree as ET
L = sys.argv[1]; IT = '{http://www.itunes.com/dtds/podcast-1.0.dtd}'; OLD = {'ja': '1123d3278', 'en': '116ebc668', 'fr': '116edeccc'}[L]
old = ET.fromstring(urllib.request.urlopen(urllib.request.Request(f'https://anchor.fm/s/{OLD}/podcast/rss', headers={'User-Agent': 'Mozilla/5.0'})).read()).findall('.//item')
new = {i.findtext('guid'): i for i in ET.parse(f'public/{L}/feed.xml').getroot().findall('.//item')}
sec = lambda i: sum(int(x) * 60 ** n for n, x in enumerate(reversed(i.findtext(IT + 'duration').split(':'))))
print('今の番組', len(old), '本／新しいリスト', len(new), '本')
print('新しいリストにない回：', [i.findtext('title') for i in old if i.findtext('guid') not in new])
both = [(i, new[i.findtext('guid')]) for i in old if i.findtext('guid') in new]
print('公開日が違う回：', [a.findtext('title') for a, b in both if day(a.findtext('pubDate')) != day(b.findtext('pubDate'))])
print('長さが2秒以上違う回：', [a.findtext('title') for a, b in both if abs(sec(a) - sec(b)) > 2])
print('番号を直す回：', [(b.findtext('title'), a.findtext(IT + 'season'), a.findtext(IT + 'episode'), '→', b.findtext(IT + 'season'), b.findtext(IT + 'episode')) for a, b in both if (a.findtext(IT + 'season'), a.findtext(IT + 'episode')) != (b.findtext(IT + 'season'), b.findtext(IT + 'episode'))])
print('題名を直す回：', [(a.findtext('title'), '→', b.findtext('title')) for a, b in both if a.findtext('title') != b.findtext('title')])
print('増える回：', [i.findtext('title') for g, i in new.items() if g not in {a.findtext('guid') for a in old}])
