# Standard-07 完整扫描中的退休 inode 计费

GPT-6.2 Astra · 仅计划

1. 新失败限于无业务的SQLite/rename正控。第6条成功完成1.757272ms复核并记录atomic-data.json inode 29888181/nlink=0、3字节、8个512B块；第7条从采样起点到异常约2.035426ms，短于10ms。依据冻结measure源码、同单调时钟，scratch-recheck-not-bounded对应 followup 非空，而非超时；错误未保留followup具体inode，不可声称已确认哪个文件退休。第8条同scope见3个已删除inode合计12288 B。此前19,631次扫描中的48个generic皆见证nlink=0，不能倒推更早业务失败的具体叶。原业务与此次控件均未签收任何新测试成绩。

2. 仅新私有observer/受限日志和资格脚本；分清sample完整返回携带的retirement列表与Retry未完整返回。允许第一遍完整（可含retirements）或一次事前身份已证的不完整Retry触发唯一重扫。第二遍必须完整；再抛Retry即拒绝，任何未固定或条件不明立即拒绝，10ms从首次扫描/转换的保守起点计，不因重试重新放宽。仅当第二遍完整且两组所有对象均在同父同mount、先见单链接且持续持有O_PATH fd、dev/inode身份恒定，才允许其非空retirements。按(mount,dev,ino)跨遍去重，记录两个遍次state、具体相对路径、nlink/size/blocks和时间，后续不递归扫描；异常先写出有界细节。

3. 所有pin保留至受控scope退出和最终采样；每次完整扫描对活跃与已删除对象逐fd fstat，分别按实际逻辑/分配字节计全量，无重复。不只累加刚退休对象。第一遍和第二遍任一已观察阈值或物理floor违规立即触发停止，不能以后一次较低计数抵消；不完整遍保留已见高水位且不刷新完整采样时间。路径/8MiB单件、48MiB停止/64MiB预算、512计数及fd上限、同dev不同mount、真实多链接/非普通/外部路径、PID/start_tick、采样间隔、磁盘余量均沿原规则严格拒绝。

4. 无业务RED/GREEN：固定barrier使两次完整遍各见一个不同的合法退休inode，验证旧版拒绝，候选一次重扫成功、两组都记录且fd持续增长计费；分别验证初次Retry+第二遍完整含退休可验、连续Retry/10ms外/任一越限/未固定nlink0/父或mnt变化/多链接/非法类型/已删除fd持续写入/超时均拒。对同真实ext4、同bwrap布局、同版observer+owned_watch运行原paced SQLite/rename与正负控，完整样本可复核且无误停；若未复现双退休条件，补确定性真实VFS对照，禁止单凭最终干净目录准入。

5. 额度：81.7MB仅为未计完的新余量估计。开始资格前和实际业务前分别重扫全部既有计费根、07首试私有根、新旧资格scratch/证据以及将发生的最大写入；按st_dev/inode去重且加入所有增量、256MiB波动、10GiB物理保底及32GiB真实产品条件。若合格，可把本轮第一次已通过的新observer 8MiB及48MiB真控直接作为业务前置，不再写第二套48MiB：同一业务lease连续持有、控制和业务的源码/解释器/挂载参数/observer实际加载摘要相同，控制receipt含双wait、dev、触阈值耗时和峰值；业务重新实测同ext4与floor、独占新空叶身份、配置/源代。不同inode是预期，须各自绑定；旧版本、丢失lease、无可核验原件或预算不足均不复用。资格后若条件改变且重复控制不合预算则暂停，不清历史，不按假想回收抵扣。

6. 所有控制及复用链均获证后，依前轮准入一次独立development-02真实两节点；保持失败记录、稳定槽序、六个reset分支、双冷读与产品32GiB硬守卫。此轮仅计划；若无完整证明，保持暂停。

## 输入 SHA256

- 78935427573ad19358ad1de24ee33d7ad9040bd1da000587b7898e385d2df883  `/tmp/bigsmall-disk07-observer-qualification-f_3dh7zc/writers-evidence/outer-wait.json`
- 08ddc5b9ef19722411aa852fe89c210d7464eb3c3192d1883d5d2c4dbe0ea4a1  `/tmp/bigsmall-disk07-observer-qualification-f_3dh7zc/writers-evidence/disk-watch.jsonl`
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  `/tmp/bigsmall-disk07-observer-qualification-f_3dh7zc/writers-evidence/supervisor.stderr`
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  `/tmp/bigsmall-disk07-observer-qualification-f_3dh7zc/writers-evidence/wire.bin`
- 06e0d18da6613bcfb6f79608a44ad1b8e9d8ddc24bec7582688b39a6f001d59d  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_disk_observer.py`
- b5dc57d9641703d0df14dab6589eda58b47f16cf50b9ff33bc9192270c6329ee  `/tmp/bigsmall-standard10-bounded-driver-01/check_standard07_disk_observer.py`
- a1855689fcc4d8dab88f007d02206ddf926df2e095472ac734e73a7a4aaf8f96  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_disk_owned_watch.py`
- d8746bef44cd39c3559b4c1525213ae97b276999927e975b1acbe2b690326e6a  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_disk_scope.py`
- 826eac89bcafb7e8be5f1805ba22f7ed4ef0894e0b8ca47574a66d3633d5213f  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-scratch-vfs-race-01.json`
- 72418989c7d43a88b2019baf0378e78adb862d9a40e79866c6e98f7d935fd580  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-host-space-observation-02.json`
- b3caa46cda22f966b27c9570e77c4746cd5e6dee72b74cc6b40f58d633b60eca  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-scratch-observer-race-20261203/plan.json`
- 98902d0818e63a46ca1804b451632d0d1764dd1c2d8918e47cbb05a149c0930c  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-real-disk-reserve-20261203/plan.json`
