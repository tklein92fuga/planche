import sys,json,urllib.parse,urllib.request,subprocess,gzip
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));import catalog
query='''SELECT ?game ?mc ?steam ?gog ?epic ?ms ?ps ?nintendo ?humble WHERE {
VALUES ?prop {wdt:P2725 wdt:P6278 wdt:P5885 wdt:P5971 wdt:P8084 wdt:P4477}
?game ?prop ?store.
OPTIONAL {?game wdt:P1712 ?mc} OPTIONAL {?game wdt:P1733 ?steam}
OPTIONAL {?game wdt:P2725 ?gog} OPTIONAL {?game wdt:P6278 ?epic}
OPTIONAL {?game wdt:P5885 ?ms} OPTIONAL {?game wdt:P5971 ?ps}
OPTIONAL {?game wdt:P8084 ?nintendo} OPTIONAL {?game wdt:P4477 ?humble}
FILTER(BOUND(?mc)||BOUND(?steam))
}'''
url='https://query.wikidata.org/sparql?'+urllib.parse.urlencode({'query':query,'format':'json'})
r=urllib.request.Request(url,headers={'User-Agent':'Planche/1.0 personal cultural catalog','Accept':'application/sparql-results+json'})
data=json.loads(subprocess.check_output(['curl','-fsSL','--max-time','55',url]))

with catalog.connect() as c:
 works=c.execute("SELECT id,"+catalog.CANONICAL+" AS canonical FROM works WHERE type='game'").fetchall();lookup={r['id']:r['canonical'] for r in works};lookup.update({r['canonical']:r['canonical'] for r in works})
 count=0
 stores={'steam':('Steam','https://store.steampowered.com/app/'),'gog':('GOG','https://www.gog.com/'),'epic':('Epic Games Store','https://store.epicgames.com/fr/p/'),'ms':('Xbox / Microsoft Store','https://www.microsoft.com/store/productId/'),'ps':('PlayStation Store','https://store.playstation.com/fr-fr/product/'),'nintendo':('Nintendo eShop','https://ec.nintendo.com/apps/'),'humble':('Humble Store','https://www.humblebundle.com/store/')}
 for raw in data['results']['bindings']:
  v={k:x['value'] for k,x in raw.items()};mc=v.get('mc','');slug=mc.rstrip('/').split('/')[-1]
  ident=lookup.get('steam:'+v.get('steam','')) or lookup.get('metacritic:'+slug)
  if not ident:continue
  for key,(provider,base) in stores.items():
   if key not in v:continue
   value=v[key];url=value if value.startswith('https://') else base+urllib.parse.quote(value,safe='/')
   c.execute('INSERT OR REPLACE INTO availability VALUES(?,?,?,?,?)',(ident,provider,'game',url,catalog.stamp()));count+=1
 rows=[dict(r) for r in c.execute('SELECT * FROM availability ORDER BY id,provider')]
 (ROOT/'data'/'availability.json.gz').write_bytes(gzip.compress(json.dumps(rows,ensure_ascii=False).encode(),mtime=0))
 print('Matched store records:',count,'Total:',len(rows))
