"""日本語版：python3 import_ja.py 今の番組の控え.xml 次の回の日付
もう配信した回は、今の番組の題名・説明・識別番号・公開日を引き継ぐ。残りは毎朝7時に1本ずつ"""
import json, re, sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from xml.etree import ElementTree as ET
from audio import level, seconds
SRC = Path.home() / 'Library/Mobile Documents/iCloud~md~obsidian/Documents/Output/Spotify配信'
HERE = Path(__file__).parent
IT = '{http://www.itunes.com/dtds/podcast-1.0.dtd}'
when = datetime.fromisoformat(sys.argv[2]).replace(hour=7, tzinfo=timezone(timedelta(hours=9)))
norm = lambda s: re.sub(r'\W', '', s)
# 題名は「第2章まとめ」だが、音声は第10話だった回（音を照合して確かめた）。本物のまとめは未配信
WRONG = {'感性の進化｜第10部 第2章まとめ': (4, 26)}
LATE = {(4, 27): '2026-12-04T12:00:00+09:00'}  # 抜けていた回は、順番どおりの場所（26と28の間）に入れる

files = {(s, int(f.name[:2])): f for s in range(1, 5) for f in sorted((SRC / f'Season{s}').glob('*.mp3'))}
meta = {}
for s in range(1, 5):
    md = (SRC / f'Season{s}/メタデータ.md').read_text('utf-8')
    for part in re.split(r'(?m)^(?=#{2,3} )', md):
        e, t, d = re.search(r'エピソード番号\*\*[:：]\s*(\d+)', part), re.search(r'\*\*タイトル\*\*[^\n]*\n+```\n(.*?)\n```', part, re.S), re.search(r'\*\*説明[^\n]*\n+```\n(.*?)\n```', part, re.S)
        if e and t and d: meta[(s, int(e[1]))] = (t[1].strip(), d[1].strip())
old = {}
for i in ET.parse(sys.argv[1]).getroot().iter('item'):
    title = i.findtext('title').strip()
    hit = [WRONG[title]] if title in WRONG else [k for k, f in files.items() if norm(title).startswith(norm(f.stem[3:])) or norm(title) in norm(f.stem[3:])]
    if not hit:  # 題名を変えた回は、シーズンと番号で探す
        hit = [(int(i.findtext(IT + 'season')), int(i.findtext(IT + 'episode')))]
    assert len(hit) == 1 and hit[0] not in old, (title, hit)
    k = hit[0]; live = sum(int(x) * 60 ** n for n, x in enumerate(reversed(i.findtext(IT + 'duration').split(':'))))
    if abs(seconds(files[k]) - live) > 2: print('長さが違う', k, title, live, round(seconds(files[k])))
    text = (title, i.findtext('description').strip()) if title not in WRONG else meta[k]
    if text[0] != title: print('題名を直す', k, title, '→', text[0])
    if (i.findtext(IT + 'season'), i.findtext(IT + 'episode')) != (str(k[0]), str(k[1])): print('番号を直す', title, i.findtext(IT + 'season'), i.findtext(IT + 'episode'), '→', k)
    old[k] = dict(guid=i.findtext('guid'), published=parsedate_to_datetime(i.findtext('pubDate')).isoformat(), title=text[0], description=text[1])

def make(k):
    out = HERE / 'audio/ja' / f's{k[0]}e{k[1]:02d}.mp3'
    if not out.exists() or out.stat().st_mtime < files[k].stat().st_mtime: level(files[k], out, '80k' if k[0] == 4 else '96k')
    return k, out
if '--check' not in sys.argv:
    with ThreadPoolExecutor(4) as ex: outs = dict(ex.map(make, files))
eps = []
for k in sorted(files):
    if k in old: e = old[k]
    else:
        assert k in meta, k
        if k in LATE: pub = LATE[k]
        else: pub = when.isoformat(); when += timedelta(days=1)
        e = dict(guid=f'manabi-map-ja-s{k[0]}e{k[1]:02d}', published=pub, title=meta[k][0], description=meta[k][1])
        print('これから', k, pub[:16], e['title'])
    if '--check' in sys.argv: eps.append(e); continue
    eps.append(dict(e, season=k[0], episode=k[1], file=outs[k].name, bytes=outs[k].stat().st_size, seconds=round(seconds(outs[k]))))
assert len({e['guid'] for e in eps}) == len(eps) == len(files)
if '--check' not in sys.argv: (HERE / 'shows/ja/episodes.json').write_text(json.dumps(eps, ensure_ascii=False, indent=1), 'utf-8')
print(len(eps), '本（引き継ぎ', len(old), '本）')
