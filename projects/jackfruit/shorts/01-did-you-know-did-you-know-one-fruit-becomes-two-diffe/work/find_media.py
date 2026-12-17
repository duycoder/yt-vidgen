import concurrent.futures as cf
import html
import json
import re
from pathlib import Path
import requests

COMMONS = "https://commons.wikimedia.org/w/api.php"
HEADERS = {"User-Agent": "FruitEducationShort/1.0 (Wikimedia attribution research)"}

def request(**params):
    response = requests.get(COMMONS, params={"format":"json", **params}, headers=HEADERS, timeout=20)
    response.raise_for_status()
    return response.json()["query"]

def search(query):
    result = request(action="query", list="search", srsearch=query, srnamespace=6, srlimit=18)
    return query, [entry["title"] for entry in result["search"]]

queries = [
    'file: "jackfruit" "sandwich"', 'file: "jackfruit" "pulled"', 'file: "jackfruit" "curry"',
    'file: "jackfruit" "curry" "cut"', 'file: "jackfruit" "Kerala" "tree"',
    'file: "jackfruit" "unripe" "cut"', 'file: "jackfruit" "ripe" "bulbs"',
    'file: "jackfruit" "kerala" "ripe"', 'file: "jackfruit" "cut" filetype:video',
    'file: "jackfruit" "fruit" filetype:video', 'file: "jackfruit" "cooking"'
]
with cf.ThreadPoolExecutor(max_workers=6) as pool:
    results = dict(pool.map(search,queries))
Path("work/commons-search.json").write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf-8")
for query, titles in results.items():
    print(query)
    print("\n".join(titles[:13]))
