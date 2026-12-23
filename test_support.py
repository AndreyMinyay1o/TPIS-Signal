import sqlite3, tempfile, unittest
from pathlib import Path
from signal_lab import ROOT,read_posts,analyse,save
from card import CardReader
class Support(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.folder = Path(d.name)
        self.posts,self.errors = read_posts(ROOT/'data/demo.csv')

    def test_card(self):
        target = self.folder/'data.sqlite'
        db = sqlite3.connect(target)
        data = analyse(self.posts)
        data['rejected'] = self.errors
        rid = save(db,self.posts,data)
        db.close()
        reader = CardReader(target)
        rows = reader.find(rid,'D','B')
        self.assertEqual([(e.post_a,e.post_b,e.lag) for e in rows],
                         [('P02','P04',85),('P06','P08',120),('P10','P12',110)])
        self.assertEqual(reader.find(rid+1,'B','D'),[])
