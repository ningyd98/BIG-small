# SQLite 容量夹具保留原 inode

封闭种子适配已完成。AB 已记录活动事务、busy、只读和容量行；busy_timeout 约 5 秒后为 SQLITE_BUSY。capacity 的 A/B 均为 OperationalError、SQLITE_FULL(13)。第87行 unlink 后原 inode 可被重用；B 回执记录 structure，第129行要求 unregistered_or_replaced，导致整轮退出。该回执保留为身份数值可复用的证据。

仅在全新私有 sibling 复制 v2 夹具，容量分支将已登记且关闭的普通数据库在同一私有目录内 rename 到预先确认不存在的保留名。确认无活动写者和未合并 WAL，与既有封闭族规则一致。记录原 lstat 的 dev/ino 和 SHA，rename 后核保留叶为同一实体，再在原路径用原配方建容量库。保持保留叶存活到收尾，实测新旧 dev 相同而 ino 不同，复核路径映射及旧字节。若身份条件不成立，保留原件并停止；禁止通过调宽预期分支取代此对照。

沿原容量设置、真实 SQLite 写入和原签名判据，要求 B 精确走 unregistered_or_replaced，A/B 均 SQLITE_FULL(13)，比较原错误及文件副作用。其他六场景、锁等待、真实活动事务、健康/坏库替换、原读取器和候选逻辑保持原样。两个新目录执行完整七场景 AB 与 BA，分别保留原始观察、返回值、耗时、分支及退出状态，独立正反序冷读按场景核证。保留此前 AB 部分和已判定的并发 DROP INDEX 反例，候选继续淘汰。此轮仅计划，不做性能或原生验收。

## 输入 SHA256

- `4737db6dd89532aca8c4bc629e84f61ea1a9d706f91a32ca85880ee7885bc45e` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/tools/extra_sqlite_boundaries_v2.py
- `acf4c8f80952f55b59d1e7216f74ebc2ab8616e5b2072edc2a4c526691222531` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/extra-resume/stderr
- `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/extra-resume/exit
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/extra-resume/stdout
- `5549dc84287950bd8a02934364da6352e94d97c8715fd718a1edd28c6e7987d8` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/extra-resume/seed-receipt.json
- `8079ea7af5c97be1f96111ac540e7998a22922e99baeb6140ff4f95a230f3f46` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/extra-resume/extra-AB/active_writer-A/observation.json
- `dec521ea2832b5490831cf72ccb20e412c36678097cb9da1c1cbedbd1e1346f5` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/extra-resume/extra-AB/active_writer-B/observation.json
- `beafb5fe48cddf494102a852e015d06b5d2bb79c9d912351296d01f2ddb05fd8` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/extra-resume/extra-AB/busy_release-A/observation.json
- `5e930590b03177b6ba3a877a4f97a4ba9714fa8aa1da65bd3a9bfbd46d53baff` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/extra-resume/extra-AB/busy_release-B/observation.json
- `70048c5c1f8450b6dc38bb6f4736e9255097a5a664f8850a247b225d966b789c` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/extra-resume/extra-AB/busy_timeout-A/observation.json
- `bc6a32885d9296c325adbcc06db5b3e832f52bd49bf7ed577fd3d6baf54da71f` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/extra-resume/extra-AB/busy_timeout-B/observation.json
- `cd264abbb5eba12bd2cbfccfe72c3fa772a45c3dfa682bb1d59cae9e016b91b1` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/extra-resume/extra-AB/capacity-A/observation.json
- `e0a22ac426104202fa3ab45f689ad91c1cabc0db33763547cde5bb024e010b0d` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/extra-resume/extra-AB/capacity-B/observation.json
- `01db626748bbe97787976b48494a3539d7e85358ccc8d1c9aa2b12aa8de2c723` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/extra-resume/extra-AB/readonly-A/observation.json
- `97b23b1ff2377a6f6f6d6c18f06845f95249e7cf902ee0d2d80e3172c920ded5` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/extra-resume/extra-AB/readonly-B/observation.json
- `f1e7a793f79e19bb67551809fc456cfa59a717d753903de0a05772eca452913a` /tmp/bigsmall-b0-sqlite-init.O0PWu0hF/evidence/semantic-controls.json
- `326aa0203f5b8ef17ed606149c61a9e37d59bfd5f76dd976629f04e73223bd2a` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-sqlite-extra-closed-family-20261205/plan.json
