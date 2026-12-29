import json, re, html, sys, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

SITE = 'https://rael-lgtm.github.io/Omroep-West/'
MAX_BERICHTEN = 20
MAX_TEKENS = 220
# bestand: waar de berichten komen; overslaan: rubrieken die niet op het scherm hoeven
SCHERMEN = [
    {'naam': 'Omroep West', 'url': 'https://www.omroepwest.nl/rss/nieuws', 'bestand': 'news.json', 'overslaan': set()},
    {'naam': 'Westland (Rodi)', 'url': 'https://www.rodi.nl/westland/rss', 'bestand': 'westland/news.json',
     'overslaan': {'speel mee', 'partnerbijdrage'}},
]

def haal(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (NewsDisplay/1.0)'})
    with urllib.request.urlopen(req, timeout=30) as response:
        return response.read()

def clean(s):
    return html.unescape(re.sub(r'<[^>]+>', '', s or '')).strip()

def kort(s):
    if len(s) <= MAX_TEKENS:
        return s
    return s[:MAX_TEKENS].rsplit(None, 1)[0].rstrip(' ,;:.') + '…'

def foto(entry):
    for child in entry:
        tag = child.tag.lower()
        if tag.endswith(('thumbnail', 'content', 'enclosure')):
            candidate = child.attrib.get('url', '')
            if candidate.startswith('https://') and (tag.endswith(('thumbnail', 'content')) or 'image' in child.attrib.get('type', '')):
                return candidate
    match = re.search(r'<img[^>]+src=["\'](https://[^"\']+)', entry.findtext('description') or '', re.I)
    return html.unescape(match.group(1)) if match else ''

def lees(scherm):
    items = []
    for entry in ET.fromstring(haal(scherm['url'])).findall('.//item'):
        if clean(entry.findtext('category')).lower() in scherm['overslaan']:
            continue
        title = clean(entry.findtext('title'))
        if title:
            items.append({'title': title, 'description': kort(clean(entry.findtext('description'))),
                          'image': foto(entry), 'url': entry.findtext('link') or ''})
        if len(items) == MAX_BERICHTEN:
            break
    if not items:
        raise RuntimeError('RSS feed bevat geen berichten')
    return {'updated': datetime.now(timezone.utc).isoformat(), 'items': items}

def main():
    gelukt = 0
    for scherm in SCHERMEN:
        try:
            data = lees(scherm)
            gelukt += 1
            print(f"{scherm['naam']}: {len(data['items'])} berichten verwerkt")
        except Exception as fout:
            print(f"::warning::{scherm['naam']}: ophalen mislukt ({fout}), vorige berichten blijven staan")
            try:
                data = json.loads(haal(SITE + scherm['bestand']))
            except Exception as fout2:
                print(f"::warning::{scherm['naam']}: ook geen vorige berichten ({fout2})")
                continue
        pad = Path(scherm['bestand'])
        pad.parent.mkdir(exist_ok=True)
        pad.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    # Alles mislukt: niet publiceren, dan blijft de vorige versie van de site staan
    if not gelukt:
        sys.exit('Geen enkele RSS feed kon worden opgehaald')

if __name__ == '__main__':
    main()
