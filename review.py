"""Регистрация решения аналитика в локальной базе."""
import sqlite3
import argparse
from pathlib import Path

def review(path,rid,gid,who,status,reason):
    if not who.strip() or not reason.strip() or status not in ('check','explained','unknown'):
        raise ValueError('Укажите аналитика, допустимый статус и основание')
    if not path.is_file():
        raise FileNotFoundError(path)
    con = sqlite3.connect(path)
    try:
        con.execute('PRAGMA foreign_keys=ON')
        with con:
            con.execute('INSERT INTO reviews(run_id,group_id,reviewer,decision,reason) VALUES(?,?,?,?,?)',
                        (rid,gid,who,status,reason))
    finally:
        con.close()

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('db',type=Path)
    p.add_argument('run',type=int)
    p.add_argument('group',type=int)
    p.add_argument('analyst')
    p.add_argument('status',choices=['check','explained','unknown'])
    p.add_argument('reason')
    a = p.parse_args()
    review(a.db,a.run,a.group,a.analyst,a.status,a.reason)
    print('Решение сохранено')
