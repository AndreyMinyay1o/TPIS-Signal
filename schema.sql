PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS runs (
 id INTEGER PRIMARY KEY, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 parameters TEXT NOT NULL, rejected TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS posts (
 run_id INTEGER REFERENCES runs(id), post_id TEXT, account TEXT NOT NULL,
 ts TEXT NOT NULL, body TEXT NOT NULL, cluster INTEGER NOT NULL,
 PRIMARY KEY (run_id,post_id)
);
CREATE INDEX IF NOT EXISTS by_cluster ON posts(run_id,cluster,ts);
CREATE TABLE IF NOT EXISTS pairs (
 run_id INTEGER REFERENCES runs(id), a TEXT NOT NULL, b TEXT NOT NULL,
 weight INTEGER NOT NULL CHECK(weight>0), retained INTEGER CHECK(retained IN (0,1)),
 PRIMARY KEY (run_id,a,b), CHECK (a<b)
);
CREATE TABLE IF NOT EXISTS matches (
 run_id INTEGER, a TEXT, b TEXT, cluster INTEGER, post_a TEXT, post_b TEXT, lag REAL,
 PRIMARY KEY (run_id,a,b,cluster),
 FOREIGN KEY (run_id,a,b) REFERENCES pairs(run_id,a,b),
 FOREIGN KEY (run_id,post_a) REFERENCES posts(run_id,post_id),
 FOREIGN KEY (run_id,post_b) REFERENCES posts(run_id,post_id)
);
CREATE TABLE IF NOT EXISTS groups_found (
 run_id INTEGER REFERENCES runs(id), group_id INTEGER, density REAL NOT NULL,
 PRIMARY KEY (run_id,group_id)
);
CREATE TABLE IF NOT EXISTS members (
 run_id INTEGER, group_id INTEGER, account TEXT, PRIMARY KEY (run_id,account),
 FOREIGN KEY (run_id,group_id) REFERENCES groups_found(run_id,group_id)
);
CREATE TABLE IF NOT EXISTS reviews (
 id INTEGER PRIMARY KEY, run_id INTEGER, group_id INTEGER, reviewer TEXT NOT NULL,
 decision TEXT NOT NULL, reason TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY (run_id,group_id) REFERENCES groups_found(run_id,group_id)
);
