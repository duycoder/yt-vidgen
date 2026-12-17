from pathlib import Path
import html,json,re,requests
work=Path('work')
path=work/'media-candidates.json'
data=json.loads(path.read_text(encoding='utf-8'))
titles={
 'pods2':'Jackfruit flesh with the seed inside shown.jpg',
 'pods3':'Artocarpus heterophyllus - Jackfruit Flesh - Kolkata 2014-06-19 4941.JPG',
 'pods4':'Artocarpus heterophyllus - Jackfruit Flesh - Kolkata 2014-06-19 4944.JPG',
}
response=requests.get('https://commons.wikimedia.org/w/api.php',params={'action':'query','format':'json','titles':'|'.join('File:'+v for v in titles.values()),'prop':'imageinfo','iiprop':'url|size|extmetadata'},headers={'User-Agent':'FruitEducationShort/1.0 (media attribution verification)'},timeout=18)
response.raise_for_status()
for page in response.json()['query']['pages'].values():
    title=page['title'][5:]
    key=[k for k,v in titles.items() if v==title][0]
    info=page['imageinfo'][0]
    def get(m):
        return html.unescape(re.sub(r"<[^>]*>", "", info['extmetadata'].get(m,{}).get('value',''))).strip()
    data[key]={'title':title,'author':get('Artist'),'licence':get('LicenseShortName'),'licence_url':get('LicenseUrl'),
         'page':info['descriptionurl'],'original':info['url'],'description':get('ImageDescription')}
path.write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf-8')
for key in ['tree4','pods3','bbq','tree2','tree3','tree11','prep3','prep1','curry3','bbq3','gold3','pods2','curry1','pods4','tree1']:
    row=data[key]
    print(key,row['author'],row['licence'],row['licence_url'],row['page'])
