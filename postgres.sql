-- Проект серверной схемы для новой БД PostgreSQL. Отдельно от исполняемой SQLite.
BEGIN;
CREATE TABLE runs (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 created_at timestamptz NOT NULL DEFAULT current_timestamp,
 parameters jsonb NOT NULL, rejected jsonb NOT NULL);
CREATE TABLE posts (
 run_id bigint REFERENCES runs, post_id text, account text NOT NULL,
 ts timestamptz NOT NULL, body text NOT NULL, cluster integer NOT NULL CHECK(cluster>=-1),
 PRIMARY KEY(run_id,post_id));
CREATE INDEX by_cluster ON posts(run_id,cluster,ts);
CREATE TABLE pairs (
 run_id bigint REFERENCES runs, a text COLLATE "C", b text COLLATE "C",
 weight integer NOT NULL CHECK(weight>0), retained boolean NOT NULL,
 PRIMARY KEY(run_id,a,b), CHECK(a<b));
CREATE TABLE matches (
 run_id bigint, a text COLLATE "C", b text COLLATE "C", cluster integer CHECK(cluster>=0),
 post_a text NOT NULL,post_b text NOT NULL,lag double precision NOT NULL CHECK(lag>=0),
 PRIMARY KEY(run_id,a,b,cluster),
 FOREIGN KEY(run_id,a,b) REFERENCES pairs,
 FOREIGN KEY(run_id,post_a) REFERENCES posts,
 FOREIGN KEY(run_id,post_b) REFERENCES posts);
CREATE TABLE groups_found (
 run_id bigint REFERENCES runs,group_id integer,density double precision NOT NULL CHECK(density BETWEEN 0 AND 1),
 PRIMARY KEY(run_id,group_id));
CREATE TABLE members (
 run_id bigint,group_id integer NOT NULL,account text,PRIMARY KEY(run_id,account),
 FOREIGN KEY(run_id,group_id) REFERENCES groups_found);
CREATE TABLE reviews (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 run_id bigint NOT NULL,group_id integer NOT NULL,reviewer text NOT NULL,
 decision text NOT NULL CHECK(decision IN ('check','explained','unknown')),
 reason text NOT NULL CHECK(length(trim(reason))>0), created_at timestamptz DEFAULT current_timestamp NOT NULL,
 FOREIGN KEY(run_id,group_id) REFERENCES groups_found);
COMMIT;
