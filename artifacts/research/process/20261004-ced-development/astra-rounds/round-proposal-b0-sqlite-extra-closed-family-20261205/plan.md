# SQLite 附加对照的封闭种子族

十五种核心 SQLite 对照两顺序完成；独立未协作 writer 的 DROP INDEX 已推翻候选等价性，淘汰判定保持。追加夹具尚未进入 busy、只读、容量满、inode 更换或活动事务。原脚本第22行 command_state(seed) 及第26行 mode=ro 都可能触碰原族；第29行在读后断言不存在边车。现场主库仍等于注册摘要、WAL 为0字节、SHM 为32768字节；此次失败只说明原族不再满足该夹具的无边车假设。

先核无活动 writer、组全部退出，普通文件/非链接、同 dev/inode、族成员白名单、尺寸和 SHA 在复制前后一致。原种子只做字节读取，禁止在原路径调用 command_state、connect、checkpoint 或删除边车。若不能证明静止或 WAL 非空，即停止本修订。SHM 作为本次原件留存。

新 sibling 只修改种子适配。由 registered.json["schema"] 依 registered_state 的精确结构，将 layout 中每种查询的有序行与迁移行还原为 tuple-of-tuples，保留字典键、SQLite typeof 字段、NULL、数值、顺序及 UTC，重编码须复现原登记；owner 取同一登记。确需实际 SQL 的 command_state 或交叉检查，在独立 scratch 先完整复制已封闭 DB/WAL/SHM 族，另取已证明空 WAL 的主库独立副本才可 immutable=1 核验注册 schema、迁移、owner；任何差异留原拒绝。后续各场景从该已核主库建立全新隔离库，保持原真实连接与写者，不向测试对象传 immutable=1。

先以只读快照对照复现旧断言、核新适配结果，拒绝主库摘要漂移、非空 WAL、非预期附件、不同迁移行或错误行类型。之后在新目录按原范围记录各附加场景的原版和候选返回/异常、时序、锁和文件副作用，双顺序冷读。旧种子及所有失败字节维持原样；任何新差异单列。附加结果仅补边界说明，无性能测量、原生或线上运行。

## 输入 SHA256

- `4e16b737e91440d86c72194f063e36e0386147b87dab10121b4e6acf09974d32` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/extra.stderr
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/extra.stdout
- `f1e7a793f79e19bb67551809fc456cfa59a717d753903de0a05772eca452913a` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/semantic-controls.json
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/run.exit
- `caeed39307c27c23a8b9f293b7267466307b66bd7677df375647645c3087bdd6` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/pins-verified.json
- `1ac3628f120ff117106d943a3831462fa4b026fbbec27fb34fa619c970e40c74` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/seed/registered.json
- `ffb2c96b48da08889f14b697165838e26552e277a388f9371fea8e3beb05d1c3` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/seed/source.sqlite
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/seed/source.sqlite-wal
- `fd4c9fda9cd3f9ae7c962b0ddf37232294d55580e1aa165aa06129b8549389eb` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/seed/source.sqlite-shm
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/seed/source.sqlite.publication.lock
- `3995eb56cb12e9ca32be259db9a9e160ac8a137881cc70ca932cd1a27b8d7bf4` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/tools/extra_sqlite_boundaries.py
- `6ffeb3c3fd7ff408af6ddc6b08bc39fa1d6c29fcbea45c0f3780db222dd36ed9` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/tools/initialize_candidate.py
- `22a1005c7da7f53312eff52bbc9499af7ca360be12dc8280dea6fa0bae6e7cd1` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/tools/run_sqlite_init_ab.py
- `3c0997cafda361e179eac6f76a7043dc1a87fc3eb58496fcfb83bc50126b65a3` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/tools/sqlite_writer.py
- `21363470892161e9c1fd3b2134e923a95927491e2e73081e7f6522fdcb3d6282` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/tools/hold_sqlite.py
- `8df7e763ab2ea69c40ad883ec7b51b167fc9948de8a2cb6dddf03490c100f865` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-sqlite-initialize-exact-schema-fast-path-20261205/plan.json
