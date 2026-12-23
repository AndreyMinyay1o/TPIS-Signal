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

    def test_csv_shape(self):
        f = self.folder/'demo.csv'
        f.write_text('post_id,account,ts,text,text\n',encoding='utf-8')
        with self.assertRaises(ValueError):
            read_posts(f)
        f.write_text('post_id,account,ts,text\nA,B,2026-10-01T10:00Z,one,two\n',encoding='utf-8')
        self.assertEqual(read_posts(f)[1],[[2,'лишнее поле']])

    def test_group_limit(self):
        self.assertEqual(analyse(self.posts,min_group=5)['groups'],[])
        self.assertEqual(len(analyse(self.posts,min_group=4)['groups']),1)
        with self.assertRaises(ValueError):
            analyse(self.posts,min_group=2)

    def test_window_integer(self):
        with self.assertRaises(ValueError):
            analyse(self.posts,window=120.5)

    def test_safe_export(self):
        from signal_lab import export_json
        target = self.folder/'out.json'
        export_json(target,{'status':1})
        previous = target.read_bytes()
        with self.assertRaises(TypeError):
            export_json(target,{'status':object()})
        self.assertEqual(target.read_bytes(),previous)
        self.assertEqual(list(self.folder.iterdir()),[target])

    def test_command_line(self):
        import sys, json, subprocess
        subprocess.run([sys.executable, str(ROOT/'signal_lab.py'), '--min-group','5',
                        '--out', str(self.folder)],check=True,capture_output=True)
        data = json.loads((self.folder/'run-1.json').read_text(encoding='utf-8'))
        self.assertEqual((data['parameters']['min_group'],data['groups']),(5,[]))
