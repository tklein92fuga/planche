"""Sourced storefront/JustWatch index. Unknown availability is never inferred."""
import json
import gzip
from pathlib import Path
ROOT=Path(__file__).resolve().parent
STORES=['Steam','GOG','Epic Games Store','Xbox / Microsoft Store','PlayStation Store','Nintendo eShop','Humble Store']

def install(conn):
    conn.execute('CREATE TABLE IF NOT EXISTS availability(id TEXT,provider TEXT,kind TEXT,url TEXT,checked TEXT,PRIMARY KEY(id,provider))')
    conn.execute('CREATE INDEX IF NOT EXISTS availability_provider ON availability(provider,id)')
    conn.execute('CREATE TABLE IF NOT EXISTS availability_seed(version TEXT PRIMARY KEY)')
    seed=ROOT/'data'/'availability.json.gz'
    version=str(seed.stat().st_mtime_ns) if seed.exists() else ''
    if version and not conn.execute('SELECT 1 FROM availability_seed WHERE version=?',(version,)).fetchone():
        for row in json.loads(gzip.decompress(seed.read_bytes())):
            conn.execute('INSERT OR REPLACE INTO availability VALUES(?,?,?,?,?)',tuple(row[k] for k in ('id','provider','kind','url','checked')))
        conn.execute('DELETE FROM availability_seed');conn.execute('INSERT INTO availability_seed VALUES(?)',(version,))

def record(conn,ident,kind,result):
    if not result.get('verified'):return
    conn.execute('DELETE FROM availability WHERE id=?',(ident,))
    if kind in ('film','tv'):
        providers={offer['provider'] for offer in result.get('offers',[]) if offer.get('provider')}
    else:
        providers={'Steam'} if result.get('url','').startswith('https://store.steampowered.com/app/') else set()
    for provider in providers:
        conn.execute('INSERT OR REPLACE INTO availability VALUES(?,?,?,?,?)',(ident,provider,kind,result.get('url',''),result.get('checked','')))

def options(conn):
    rows=conn.execute('SELECT provider,kind,count(DISTINCT id) AS count FROM availability GROUP BY provider,kind ORDER BY provider COLLATE NOCASE').fetchall()
    return [dict(r) for r in rows]
