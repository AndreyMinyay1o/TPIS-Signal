"""ИС «Сигнал». Локальная обработка CSV без запросов к платформам."""
import argparse
from tempfile import NamedTemporaryFile
import csv
import json
import sqlite3
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from sklearn.cluster import DBSCAN
from sklearn.feature_extraction.text import TfidfVectorizer

ROOT = Path(__file__).resolve().parent

def read_posts(path):
    posts, rejected, seen = [], [], set()
    with open(path, encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f, strict=True)
        if not {'post_id', 'account', 'ts', 'text'} <= set(reader.fieldnames or []):
            raise ValueError('Ожидаются post_id, account, ts, text')
        if len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError('Повторяющийся заголовок CSV')
        for n, row in enumerate(reader, 2):
            if None in row:
                rejected.append([n,'лишнее поле'])
                continue
            try:
                pid, who, ts, body = [(row[k] or '').strip()
                                      for k in ('post_id','account','ts','text')]
                if not all((pid, who, body, ts)) or not any(c.isalnum() for c in body):
                    raise ValueError('пустое поле или текст без слов')
                if pid in seen:
                    raise ValueError('дубликат post_id')
                try:
                    t = datetime.fromisoformat(ts)
                    if t.tzinfo is None:
                        raise ValueError
                    t = t.astimezone(timezone.utc)
                except (ValueError, OverflowError):
                    raise ValueError('неверное время или нет часового пояса') from None
                posts.append((pid, who, t, body))
                seen.add(pid)
            except ValueError as exc:
                rejected.append([n,str(exc)])
    return sorted(posts), rejected

def analyse(posts, window=120, threshold=2, eps=0.2, min_group=3):
    if (not isinstance(window,int) or window < 0 or threshold < 1
            or not isinstance(min_group,int) or min_group < 3 or not 0 < eps <= 1):
        raise ValueError('Некорректные параметры')
    by_cluster, evidence = defaultdict(list), defaultdict(dict)
    labels = []
    if posts:
        x = TfidfVectorizer(analyzer='char_wb', ngram_range=(3,5)).fit_transform(
            row[3] for row in posts)
        labels = DBSCAN(metric='cosine', eps=eps, min_samples=2).fit_predict(x).tolist()
    for row, label in zip(posts, labels):
        if label >= 0:
            by_cluster[label].append(row)
    for k, rows in by_cluster.items():
        rows.sort(key=lambda r:r[2])
        for i, p in enumerate(rows):
            for j in range(i+1, len(rows)):
                q = rows[j]
                lag = (q[2]-p[2]).total_seconds()
                if lag > window:
                    break
                if p[1] == q[1]:
                    continue
                a,b = sorted((p,q),key=lambda r:r[1])
                ev = evidence[a[1],b[1]]
                item = (lag, a[0], b[0])
                ev[k] = min(item,ev.get(k,item))
    adj, pairs = defaultdict(set), []
    for (a,b), ev in sorted(evidence.items()):
        keep = len(ev) >= threshold
        pairs.append(dict(a=a,b=b,weight=len(ev),retained=keep,
                          evidence=[(k,*ev[k]) for k in sorted(ev)]))
        if keep:
            adj[a].add(b)
            adj[b].add(a)
    groups, unseen = [], set(adj)
    while unseen:
        stack, component = [min(unseen)], set()
        while stack:
            a = stack.pop()
            if a in unseen:
                unseen.remove(a)
                component.add(a)
                stack.extend(adj[a] & unseen)
        n = len(component)
        m = sum(len(adj[v]) for v in component)//2
        if n >= min_group:
            groups.append(dict(members=sorted(component),edges=m,density=2*m/(n*(n-1))))
    return dict(parameters=dict(window=window,threshold=threshold,eps=eps,min_samples=2,min_group=min_group),
                accepted=len(posts),clusters=len(by_cluster),noise=labels.count(-1),
                labels=labels,pairs=pairs,groups=groups)

def save(db,posts,result):
    db.executescript((ROOT/'schema.sql').read_text(encoding='utf-8'))
    with db:
        rid = db.execute('INSERT INTO runs(parameters,rejected) VALUES (?,?)',
            (json.dumps(result['parameters']),json.dumps(result['rejected'],ensure_ascii=False))).lastrowid
        for (pid,a,t,body),k in zip(posts,result['labels']):
            db.execute('INSERT INTO posts VALUES (?,?,?,?,?,?)',(rid,pid,a,t.isoformat(),body,k))
        for p in result['pairs']:
            key = rid,p['a'],p['b']
            db.execute('INSERT INTO pairs VALUES (?,?,?,?,?)', (*key,p['weight'],p['retained']))
            for k,lag,x,y in p['evidence']:
                db.execute('INSERT INTO matches VALUES (?,?,?,?,?,?,?)',(*key,k,x,y,lag))
        for i,g in enumerate(result['groups'],1):
            db.execute('INSERT INTO groups_found VALUES (?,?,?)',(rid,i,g['density']))
            db.executemany('INSERT INTO members VALUES (?,?,?)',[(rid,i,a) for a in g['members']])
    return rid

def export_json(path, data):
    """Файл назначения заменяется только после завершения сериализации."""
    with NamedTemporaryFile(dir=path.parent,delete=False) as f:
        temp = Path(f.name)
    try:
        temp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv',nargs='?',type=Path,default=ROOT/'data/demo.csv')
    parser.add_argument('--min-group',type=int,default=3)
    parser.add_argument('--window',type=int,default=120)
    parser.add_argument('--threshold',type=int,default=2)
    parser.add_argument('--eps',type=float,default=.2)
    parser.add_argument('--out',type=Path,default=Path('result'))
    args = parser.parse_args()
    posts,rejected = read_posts(args.csv)
    if not posts:
        parser.error('Нет пригодных записей. '+str(rejected))
    result = analyse(posts,args.window,args.threshold,args.eps,args.min_group)
    result['rejected'] = rejected
    args.out.mkdir(exist_ok=True,parents=True)
    db = sqlite3.connect(args.out/'signal.sqlite')
    try:
        rid = save(db,posts,result)
    finally:
        db.close()
    result['run_id'] = rid
    path = args.out/f'run-{rid}.json'
    export_json(path,result)
    print(path, 'Принято',len(posts),'Отклонено',len(rejected),'Группы',result['groups'])

if __name__ == '__main__':
    main()
