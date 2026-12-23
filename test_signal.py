import sqlite3
import tempfile
import unittest
from pathlib import Path
from signal_lab import ROOT,read_posts,analyse,save
from review import review

class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.posts,cls.errors = read_posts(ROOT/'data/demo.csv')
        cls.r = analyse(cls.posts)
        cls.r['rejected'] = cls.errors
        cls.edges = {p['a']+p['b']:p for p in cls.r['pairs']}

    def test_input(self):
        self.assertEqual((len(self.posts),[e[0] for e in self.errors]),(18,[20,21]))
    def test_clusters(self):
        self.assertEqual((self.r['clusters'],self.r['noise']),(4,2))
    def test_boundary_inclusive(self):
        self.assertEqual(self.edges['BD']['evidence'][1][1],120)
        self.assertEqual(self.edges['BD']['weight'],3)
    def test_control(self):
        self.assertFalse(self.edges['EF']['retained'])
        self.assertNotIn('EJ',self.edges)
    def test_groups(self):
        self.assertEqual(self.r['groups'],[dict(members=list('ABCD'),edges=5,density=5/6)])
    def test_windows(self):
        self.assertEqual([analyse(self.posts,w)['groups'][0]['edges'] for w in [60,120,180]],[2,5,6])
    def test_repeated_text(self):
        p = self.posts[:4]+[('X','A',self.posts[0][2],self.posts[0][3])]
        r = analyse(p)
        self.assertEqual(len(r['pairs']),6)
        self.assertTrue(all(x['weight']==1 for x in r['pairs']))
        self.assertFalse(r['groups'])
    def test_storage_and_review(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'data.sqlite'
            db = sqlite3.connect(path)
            rid = save(db,self.posts,self.r)
            self.assertEqual(db.execute('SELECT count(*) FROM matches').fetchone()[0],19)
            review(path,rid,1,'expert','unknown','Нет первоисточника')
            self.assertEqual(db.execute('SELECT count(*) FROM reviews').fetchone()[0],1)
            with self.assertRaises(sqlite3.IntegrityError):
                review(path,rid,11,'expert','unknown','Группы нет')
            db.close()
    def test_parameters(self):
        with self.assertRaises(ValueError):
            analyse(self.posts,-1)
    def test_missing_header(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'demo.csv'
            p.write_text('a,b,c',encoding='utf-8')
            with self.assertRaises(ValueError):
                read_posts(p)
