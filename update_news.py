import json, re, html, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
URL = 'https://www.omroepwest.nl/rss/nieuws'
req = urllib.request.Request(URL, headers={'User-Agent':'Mozilla/5.0 (NewsDisplay/1.0)'})
with urllib.request.urlopen(req, timeout=30) as response:
    root = ET.fromstring(response.read())
def clean(s):
    return html.unescape(re.sub(r'<[^>]+>', '', s or '')).strip()
items=[]
for entry in root.findall('.//item')[:20]:
    title=clean(entry.findtext('title'))
    description=clean(entry.findtext('description'))[:220]
    image=''
    for child in entry:
        tag=child.tag.lower()
        if tag.endswith('thumbnail') or tag.endswith('content') or tag.endswith('enclosure'):
            candidate=child.attrib.get('url','')
            if candidate.startswith('https://') and (tag.endswith('thumbnail') or 'image' in child.attrib.get('type','') or tag.endswith('content')):
                image=candidate;break
    if not image:
        match=re.search(r'<img[^>]+src=["\'](https://[^"\']+)', entry.findtext('description') or '', re.I)
        if match:image=html.unescape(match.group(1))
    if title:items.append({'title':title,'description':description,'image':image,'url':entry.findtext('link') or ''})
if not items:raise RuntimeError('RSS feed bevat geen berichten')
Path('news.json').write_text(json.dumps({'updated':datetime.now(timezone.utc).isoformat(),'items':items},ensure_ascii=False,indent=2),encoding='utf-8')
print(f'{len(items)} berichten verwerkt')
