from pathlib import Path
from urllib.request import Request,urlopen
from concurrent.futures import ThreadPoolExecutor
import hashlib,io
from urllib.parse import quote
from PIL import Image
sources={'seeded':'Citrus junos fruits.jpg','slice':'Yuzu (intérieur).jpg','fish':'Soi yakizakana.JPG','salmon':'Salmon with doenjang, yuja crème fraîche.jpg'}
def download(item):
    label,name=item
    name=name.replace(' ','_');digest=hashlib.md5(name.encode()).hexdigest()
    url=f'https://upload.wikimedia.org/wikipedia/commons/{digest[0]}/{digest[:2]}/{quote(name)}'
    try:
        with urlopen(Request(url,headers={'User-Agent':'FruitFactsShorts/1.0 educational video production'}),timeout=15) as response: data=response.read()
        picture=Image.open(io.BytesIO(data)); picture.verify()
        Path(f'work/{label}.jpg').write_bytes(data);print(label,url,len(data))
    except Exception as e: print(label,url,repr(e))
with ThreadPoolExecutor() as threads: list(threads.map(download,sources.items()))
