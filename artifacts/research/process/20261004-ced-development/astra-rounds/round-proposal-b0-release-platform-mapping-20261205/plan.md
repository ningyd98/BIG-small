# 已签平台文件的真实映射核验

serial 2 已到 generation_checked，末次 loaded_closure 第194行拒绝 /usr/lib/locale/C.utf8/LC_CTYPE。实际平台索引有此精确键，宿主普通文件 SHA 与索引吻合。现有第178行只考虑若干硬编码子目录，locale 未被送入已签索引的摘要检查。保留旧代与本次全部日志；宿主摘要不能单独证明下次沙盒实际映射。

仅在新私有 verified_worker sibling 改平台分类。先按已有固定公钥验 envelope、代及 platform_index_sha256；把 /usr/ 作为选择检查规则的域，只有规范绝对路径精确存在于本代签名索引才可归入 verified_platform。拒绝 ../、别名逃逸、索引缺项、非普通文件、错/不可读摘要，以及映射对应设备/inode与现场文件不同；从实际 worker mountinfo 按最深匹配核只读视图及无可写子挂载。宿主可写底层仍属于已声明受信平台约束。独立记录 module、maps、audit-open 来源。/usr 的实际加载/映射先走此规则，包括原精确服务例外，不能转回跳过分支。/release、/tools、/platform-site、已批准的非 /usr 服务及 CACHE_PROBE_MISS 维持原有独立验证。

零业务微控须验证真实 locale 映射、精确条目及正确摘要；已存在但未登记的同目录文件、错摘要、仅同前缀、可写子挂载、映射身份不符和旧签名配新工具均拒绝。冻结更新后的工具 SHA、平台索引及公钥 pin，以大于2的未用序号重新测试签发。新输出根中两臂各自从 ready 到 closure 与自然终态，双冷核对全部分类及已签文件，保留撤销/replay/世代负控及 MISS 证据。若另有未登记依赖，封存首拒，不能自动纳入。本次只写计划，不签发或启动实验。

## 输入 SHA256

- `59015993b1b671273461ef1167d7a9ad76dc090d521c91102e962217ed6b6dba`  `/usr/lib/locale/C.utf8/LC_CTYPE`
- `daa696d0fe31cb1ac51c442e5ce3f07b20f5cfceb247922b14538628687b2d4c`  `/tmp/bigsmall-b0-signed-release.kITU4o/revision-b/cold-a/platform.json`
- `0c9447b676e64f0b7c13a55cd77637ae0fba25722e1f67583e7eec072a26702a`  `/tmp/bigsmall-b0-signed-release.kITU4o/revision-b/public/release.envelope`
- `c11a3ae906f727a838f4362e9fe0444b2b22489499f3e18396f72093eed95b93`  `/tmp/bigsmall-b0-signed-release.kITU4o/revision-b/complete-a/stderr`
- `98053f0598dfd6ac64e59efeb25f31112032b8261e1ee5d81f031213c38f4628`  `/tmp/bigsmall-b0-signed-release.kITU4o/revision-b/complete-a/stdout.jsonl`
- `7b0da0bb1b523b2ebeb5db2cda8945108c35eee20c706872ad308bd487a3b54f`  `/tmp/bigsmall-b0-signed-release.kITU4o/revision-b/complete-a/host.json`
- `eac823795f7e551d25eac9f595e98e41daf9390ffa17dada177535a4e856657f`  `/tmp/bigsmall-b0-signed-release.kITU4o/revision-b/tools/verified_worker.py`
- `a71000abc19cb8f325c75b0716c5f23d7d40e3bab3d3ce4fd2f1c17edcc47439`  `/tmp/bigsmall-b0-signed-release.kITU4o/revision-b/public/release.signature`
- `a3a89555ab6a32544cc2d835f69e9566d295ceb3e3c5f31a61c9d6bcc281f182`  `/tmp/bigsmall-b0-signed-release.kITU4o/revision-b/public/publisher.raw`
- `2429cd368110c59007f855d0f81bc3fb5a7123d22192fb0662a065fd1ff4bd98`  `/tmp/bigsmall-b0-signed-release.kITU4o/revision-b/public/inputs.json`
- `910a05763e790d66a0e09dd30d6266cdea554351e54d805f3bba6f6ce8dbf36f`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-release-open-audit-20261205/plan.json`
