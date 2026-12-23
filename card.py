"""Карточка совпадений по паре из сохранённого запуска."""
import argparse
import sqlite3
from pathlib import Path
from dataclasses import dataclass

@dataclass(frozen=True)
class Evidence:
    cluster: int
    lag: float
    post_a: str
    time_a: str
    body_a: str
    post_b: str
    time_b: str
    body_b: str

class CardReader:
    def __init__(self, path):
        self.path = Path(path).resolve()

    def find(self, run_id, a, b):
        a,b = sorted((a,b))
        sql = """SELECT m.cluster,m.lag,x.post_id,x.ts,x.body,y.post_id,y.ts,y.body
                 FROM matches m
                 JOIN posts x ON x.run_id=m.run_id AND x.post_id=m.post_a
                 JOIN posts y ON y.run_id=m.run_id AND y.post_id=m.post_b
                 WHERE m.run_id=? AND m.a=? AND m.b=?
                 ORDER BY m.cluster"""
        db = sqlite3.connect(self.path.as_uri()+'?mode=ro', uri=True)
        try:
            return [Evidence(*row) for row in db.execute(sql,(run_id,a,b))]
        finally:
            db.close()

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('db')
    parser.add_argument('run', type=int)
    parser.add_argument('a')
    parser.add_argument('b')
    args = parser.parse_args()
    rows = CardReader(args.db).find(args.run,args.a,args.b)
    print('Совпадений:',len(rows))
    for e in rows:
        print(f'Кластер {e.cluster}, интервал {e.lag:g} с')
        print(e.post_a, e.time_a, e.body_a)
        print(e.post_b, e.time_b, e.body_b)
