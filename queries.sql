-- Параметры SQLite :run, :a, :b задаются пользователем, a < b.
SELECT g.group_id,g.density,m.account FROM groups_found g
JOIN members m USING(run_id,group_id)
WHERE g.run_id=:run ORDER BY g.group_id,m.account;
SELECT m.cluster,m.lag,x.post_id,x.ts,x.body,y.post_id,y.ts,y.body
FROM matches m JOIN posts x ON x.run_id=m.run_id AND x.post_id=m.post_a
JOIN posts y ON y.run_id=m.run_id AND y.post_id=m.post_b
WHERE m.run_id=:run AND m.a=:a AND m.b=:b ORDER BY m.cluster;
SELECT group_id,reviewer,decision,reason,created_at FROM reviews
WHERE run_id=:run ORDER BY id;
-- Контроль числа оснований. Ожидается пустой результат.
SELECT p.run_id,p.a,p.b FROM pairs p LEFT JOIN matches m USING(run_id,a,b)
GROUP BY p.run_id,p.a,p.b,p.weight HAVING COUNT(m.cluster)<>p.weight;
