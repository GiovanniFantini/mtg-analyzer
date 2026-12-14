"""Run from repository root with python research/tournaments-20261214/capture.py."""
import sys, json, concurrent.futures, re, html
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from research_tournament_lists import acquire,fetch
root=Path(__file__).parent
out=root/'events'
out.mkdir(exist_ok=True)
url='https://www.mtgo.com/decklists/2026/12'
index=fetch(url).decode()
links=sorted(set(html.unescape(u) for u in re.findall(r'href=["\'](/decklist/[^"\']+)',index)
                 if re.search(r'/(standard|pioneer|modern|pauper)-(?:.*challenge|.*qualifier).*2026-12-(?:0[1-9]|1[0-4])',u)))
print(len(links),flush=True)
(root/'inventory.json').write_text(json.dumps(dict(date='2026-12-14',index=url,links=links),indent=2))
with concurrent.futures.ThreadPoolExecutor(5) as pool:
    records=list(pool.map(lambda link:acquire(('mtgo','https://www.mtgo.com'+link),out),links))
print(len(records),sum(len(r.get('decks',[])) for r in records),[r['error'] for r in records if 'error' in r])
