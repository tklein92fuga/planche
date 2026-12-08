import json,sqlite3,unittest
from unittest.mock import patch
import catalog,availability

class PlatformFiltersTest(unittest.TestCase):
    def setUp(self):
        self.conn=sqlite3.connect(':memory:');self.conn.row_factory=sqlite3.Row
        self.conn.executescript('CREATE TABLE works(id TEXT PRIMARY KEY,type,title,search,year,genre,creator,image,length,score,votes,evidence,edition,updated);CREATE TABLE sources(id,status,message,updated,count);')
        def add(ident,title,platforms,score=86,kind='game',canonical=None):
            proof=dict(source='Metacritic' if kind=='game' else 'IMDb',kind='rating',platforms=platforms)
            if canonical:proof['canonical']=canonical
            self.conn.execute('INSERT INTO works VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(ident,kind,title,title.lower(),'2020','RPG','','','',score,1000,json.dumps([proof]),'null','2026-12-08'))
        add('mc:a','Alpha',['PC','PlayStation 5'],canonical='steam:1')
        add('awards:a','Alpha',[],canonical='steam:1')
        add('mc:b','Beta',['PlayStation 4'],80)
        add('mc:c','Gamma',['PlayStation 5'],95)
        add('imdb:f','Film',[],90,'film')
        self.conn.execute('CREATE TABLE availability(id,provider,kind,url,checked,PRIMARY KEY(id,provider))')
        self.conn.executemany('INSERT INTO availability VALUES(?,?,?,?,?)', [('steam:1','Steam','game','',''),('steam:1','GOG','game','',''),('mc:b','GOG','game','',''),('imdb:f','Netflix','film','','')])
        self.mock=patch.object(catalog,'connect',return_value=self.conn);self.mock.start()
    def tearDown(self):self.mock.stop();self.conn.close()
    def test_exact_membership_and_canonical_deduplication(self):
        result=catalog.search({'provider':['Steam']})
        self.assertEqual(result['total'],1);self.assertEqual(result['items'][0]['id'],'steam:1')
        self.assertEqual(catalog.search({'provider':['Steam','GOG']})['total'],2)
        self.assertEqual(catalog.search({'provider':['Unknown']})['total'],0)
        self.assertEqual(catalog.search({'provider':["PC' OR 1=1 --"]})['total'],0)
    def test_combined_filters_and_empty_platform(self):
        self.assertEqual(catalog.search({'provider':['GOG'],'min_score':['85']})['items'][0]['title'],'Alpha')
        self.assertEqual(catalog.search({'provider':['Steam'],'q':['Alpha'],'year_min':['2021']})['total'],0)
        self.assertEqual(catalog.search({'provider':['Steam'],'type':['film']})['total'],0)
        self.assertEqual(catalog.search({'provider':['']})['total'],4)
    def test_options_are_distinct_and_sourced(self):
        self.assertEqual([r['provider'] for r in catalog.status()['providers']],['GOG','Netflix','Steam'])
        self.assertEqual(catalog.search({'provider':['Steam','Netflix']})['total'],2)
