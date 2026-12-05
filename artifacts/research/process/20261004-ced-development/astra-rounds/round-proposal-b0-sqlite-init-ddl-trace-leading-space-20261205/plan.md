# SQLite DDL 跟踪前导空白读回修订

原 AB、BA 两次 race_drop 的 A 侧 SQL 原串均以换行及16个空格起始，随后为 CREATE INDEX IF NOT EXISTS idx_sim_jobs_status_backend 和换行。首个离线冷读停在第68行；相邻第69行的候选侧已先用 lstrip()。

仅复制私有 reader 至新 sibling，将 A 侧这一处 sql.startswith(...) 改为 sql.lstrip().startswith(...)，同一大小写、固定索引名、原 SQL 列表与其他断言不变。核 diff 仅此一处。留存首次失败及原 SQL/库摘要，处理只作用于瞬时比较值。

正控使用两次现存原 trace，反控用内存中的不同索引名、注释前缀及缺失目标 CREATE，均不得作为正证。两个新进程正/逆序读取同一证据集，分开保存双流、退出和规范结果，均须自然0且规范结果一致。独立 writer 删除索引后，A 的首次闭库读回有索引、B 无索引；随后原 owner 读的恢复单列。持续保留该反例和淘汰判定。仅复验读取器；不重跑 SQLite 业务、性能或原生臂。

## 输入 SHA256

- `afbf0f110f67e964fcc478033049a5bfbf90201541881954fb603cc32bd016dc` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/tools/readback_sqlite_controls.py
- `f1c1a696b0c5b4714557539a4c73131913e6b6f3a8b20853dfba4d6c960b81a6` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/race.forward.stderr
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/race.forward.json
- `f1e7a793f79e19bb67551809fc456cfa59a717d753903de0a05772eca452913a` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/semantic-controls.json
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/run.exit
- `8df7e763ab2ea69c40ad883ec7b51b167fc9948de8a2cb6dddf03490c100f865` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-sqlite-initialize-exact-schema-fast-path-20261205/plan.json
- `98ee3e96218dcad13d2c5f7b8aefe408cb61547cfbd2d471be7afc5b18d2e72c` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/AB/race_drop-A/first-observation.json
- `25d1738355c2fec095f74f76d221ce811fb503358a541df72ecf443cb1be7ffa` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/AB/race_drop-A/first-observation.sqlite
- `3af5cb31fdcee601ec5ca118f05f46d6d32ac4408e8c270053325a891ef46730` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/AB/race_drop-A/independent-writer.json
- `9f074e7d72eade50fdb7004d65e5e34ee5373888f8d21389665090bd538280a7` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/AB/race_drop-A/next-real-owner-read.json
- `25d1738355c2fec095f74f76d221ce811fb503358a541df72ecf443cb1be7ffa` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/AB/race_drop-A/work.sqlite
- `3d8404199098f98e457cb1a063c60946e984ec71e7d17dfc632a8448bb50292c` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/AB/race_drop-B/first-observation.json
- `619ef55d89c667ec12e3bee57d26b419c0f3a41549feee6d406932c5b27dba1e` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/AB/race_drop-B/first-observation.sqlite
- `9aa09aa25819725313216ad0ef1672d70f50201fd8584e2a344672353a932f84` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/AB/race_drop-B/independent-writer.json
- `9f074e7d72eade50fdb7004d65e5e34ee5373888f8d21389665090bd538280a7` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/AB/race_drop-B/next-real-owner-read.json
- `25d1738355c2fec095f74f76d221ce811fb503358a541df72ecf443cb1be7ffa` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/AB/race_drop-B/work.sqlite
- `71d0fd66fdd205186bd6d8485a52aa9c1062d0d50c75b640e3b3c1dea3bf8538` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/BA/race_drop-A/first-observation.json
- `25d1738355c2fec095f74f76d221ce811fb503358a541df72ecf443cb1be7ffa` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/BA/race_drop-A/first-observation.sqlite
- `b45a4b2f24b016f8575dd6d7968791e843c929389cc4ee2474a86318bf379e8a` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/BA/race_drop-A/independent-writer.json
- `9f074e7d72eade50fdb7004d65e5e34ee5373888f8d21389665090bd538280a7` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/BA/race_drop-A/next-real-owner-read.json
- `25d1738355c2fec095f74f76d221ce811fb503358a541df72ecf443cb1be7ffa` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/BA/race_drop-A/work.sqlite
- `54482f2808151a1f8146c5cc5ccabb367e1a6ebf52634ea07b06e3efd8db47d8` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/BA/race_drop-B/first-observation.json
- `619ef55d89c667ec12e3bee57d26b419c0f3a41549feee6d406932c5b27dba1e` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/BA/race_drop-B/first-observation.sqlite
- `6a278a83ec9dfe2f0f620c4fb36a256608b83b931eab6825749a39306829d972` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/BA/race_drop-B/independent-writer.json
- `9f074e7d72eade50fdb7004d65e5e34ee5373888f8d21389665090bd538280a7` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/BA/race_drop-B/next-real-owner-read.json
- `25d1738355c2fec095f74f76d221ce811fb503358a541df72ecf443cb1be7ffa` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/BA/race_drop-B/work.sqlite
