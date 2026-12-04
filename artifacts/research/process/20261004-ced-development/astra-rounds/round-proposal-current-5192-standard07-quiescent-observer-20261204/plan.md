# Standard-07 独占 cgroup 冻结采样方案

GPT-6.2 Astra · 仅计划

1. 新无业务控制证明同一ext4 WAL在真实SQLite关闭后，目录项消失而已打开inode仍在：DT_REG/d_ino 29888854、nlink从1到0、20632字节/48块，dirfd打开ENOENT。三成员均可读的两次被冻结观察耗时14.328057/15.912707ms。仅此小型fd情形已证，尚未证明全进程映射可读、所有采样小于100ms或冻结不影响两项业务。02留存转换body表明已到preflight与recorder、发生预期转换失败且零步；wire空且无JUnit，不能签收一个或两个节点。

2. 限定新独占unit，在业务进程能开始写之前先建立scope身份、目录fd与空scratch快照。host观察器、定时和独立解冻看门狗位于受控unit之外；只操作本次精确unit及其受控后代。每轮先请求freeze，等整个cgroup.events frozen=1，再枚举全部后代cgroup/procs及PID/start_tick、namespace/mount；双读成员清单与身份，确认无迁移或未受控写者。以固定父fd/inode、mnt_id、O_NOFOLLOW走完私有目录；普通、单链接、允许路径、大小、数量、同挂载等原规则全保留。在冻结状态内仍有不一致则停止，不允许重扫猜身份。inode的逻辑/分配字节分别计入；按实际挂载身份及dev/inode去重可见与已删引用。

3. 覆盖每个任务的 /proc/PID/task/TID/fd、fdinfo及所有独立地址空间的maps/map_files。fd或mapping-only deleted WAL须有实际可复核的文件引用（如O_PATH固定map_files所指真实对象），fstat核dev/ino/type/nlink/blocks、mnt_id及本次固定父/允许来源，结合受控mount namespace验证。maps中的路径文本、(deleted)标记或VMA长度均不能代替真实分配。其他同dev的宿主只读映射与实际scratch的区分必须有证据。跨namespace数字mount ID需用实际mountinfo对应，不能简单比较两namespace数字。对未证合法来源的匿名对象拒绝；遇map_files权限不足、继承/共享外部持有者、未审计的跨scope fd转移、可能持有同盘文件的内核异步机制、遗失成员、过期pid或再取证失败，即停止准入。仅在能证明封闭写入/持有范围后使用此方法，不给未知文件假定8MiB收费。

4. 冻结不会暂停系统单调时钟。真实wall、产品deadline、SQLite超时、租约、安全阈值全部照走，不扣冻结时长。记录相邻成功采样全周期（含freeze确认、枚举/核账、thaw确认），原100ms最大gap照旧。预注册外部独立超时/可恢复动作：达到剩余采样预算前中止，finally请求thaw并等frozen=0；看门狗在observer被杀/通信失败时接管，对同PID/tick的scope先排队终止并确保解冻、待cgroup空和父wait。触阈值在冻结时即请求停止，解冻让信号递送；任何控制错误不允许继续无监督执行。记录每次耗时/最大值、冻结次数、累计停顿及最坏响应；若不能可靠解冻回收、gap超限或真实产品时序改变导致断言失败，保留终态并停止。原10ms live重扫与此新完整冻结方法分别记账，不声称已满足旧10ms条件。

5. 同租约先在相同ext4/bwrap/cgroup布局跑无业务资格：真实SQLite WAL+rename，交替打开/关闭、只剩mmap后关闭全部fd并unlink、映射和fd双持去重、重复inode/同盘外卷区分、不同线程fd表；边界用barrier固定，独立writer侧fstat校对。覆盖风险上界的目录与进程/映射数量，持续取样记录最大round-trip与gap。注入未知map/不可读、进程/子cgroup变动、错误mount、嵌套挂载、多链接/越界、freeze/thaw失败、observer异常退出；须真实受控解冻、停止和回收。不能取得mapping-only原对象，保持阻塞；禁止提高权限去扫描无关进程。验证原8MiB单件硬限不变。

6. 48MiB真控仅用本轮新控制进程：在允许树内创建多个普通文件，每件低于8MiB，实际写入并确认分配块；保持fd打开、unlink，继续以有界增量写入，预定样本在可见目录很小时而已删inode实测总分配跨48MiB，必须触发原监督SIGTERM。独立外部测量仅在核账时短暂持fd，观测完关闭；受控writer退出后最后引用自然释放。记录触发的逐inode真实size/blocks、去重、时钟、信号与wait、<=0.75s及终态<=64MiB，核同fs实际释放/无剩余句柄。不删任何历史控件；可释放空间仍须在运行峰值全额计费，不能以终态近零替代峰值准入。实时核30GiB累计、所有现存根和同时新增上限，至少10GiB物理保底、256MiB波动及原32GiB业务条件；若真控峰值或任一条件不够则暂停。

7. 所有无业务正反控和资格均有两次独立冷读后，同一租约内再次实测真盘、observer/看门狗和完整生产源码绑定，确认新空0700 scratch及其唯一rw叶，三库Git/全部节点、软件EGL/离线原权限、4GiB零swap、原1800秒。仅一次standard07-real-disk-retest-development-03，独占disk07-03-before/after；先核这些标签及业务目录未被占用。原两个测试及所有六分支原件须全、进入recorder、零物理步，两个真实三阶段/JUnit、worker/outer/wire及双冷读均签收才更新同代归账；01/02和全部对照保留。本轮仅计划。

## 输入 SHA256

- 2c2c7644b2ce467eae0f831fa3d8d6956786842a35eff4748904062e4ad38463  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-wal-identity-real-control-01.json`
- 101ba5108e5862b5f8132cf73fe29b6f005aebada72342df8b456a954273ed2e  `/tmp/bigsmall-disk07-standard-07-0_ugkb_6/pytest/test_reset_conversion_failure_0/run/collection-body-result.json`
- 72418989c7d43a88b2019baf0378e78adb862d9a40e79866c6e98f7d935fd580  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-host-space-observation-02.json`
- a53608e1638c52dcd93fc1ef2a9da652643ec7e1a6413697feff5c19df176320  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-02/standard-07/outer-wait.json`
- 4f6b5a18d99a35467af38045bd2d31704221efc97529b656ab6fa214fbdbb76b  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-02/standard-07/disk-watch.jsonl`
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-02/standard-07/wire.bin`
- 44e0b92be30a04d2328eec885f6f62d31b96b8596e2548d0ee5635074b1a653a  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-02/standard-07/scratch-before.json`
- 9ddf55587acf293924a137b72accf2ae8228c87f6ca73f95a8f759b9328ee2f5  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-02/standard-07/real-admission-after-controls.json`
- 416dc8bf0cf499d77d28f84aac8ffd12c8e94775fcc8717d60770fbad002e52f  `/tmp/bigsmall-standard10-bounded-driver-01/probe_standard07_wal_identity.py`
- b8f6b9b28fc604d7bebdf3d20b2c55b89ba2422b21a128259707cb22086e928b  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_disk_observer_v2.py`
- a1855689fcc4d8dab88f007d02206ddf926df2e095472ac734e73a7a4aaf8f96  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_disk_owned_watch.py`
- d8746bef44cd39c3559b4c1525213ae97b276999927e975b1acbe2b690326e6a  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_disk_scope.py`
- 963f24f57f1746e8da2fc1ff30af813126632d0735bcb6b3a551cfaaa64bd858  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_disk_guard.py`
- 82c488bb994296fbeed3f4a80b8ba9d3255d413bbc5eda84b639af50a37a7853  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_disk_wire.py`
- fe0b6c417eefce9fcec46392489369d8e9b07e23a29ae9f905aed1d16549a120  `configs/research/native_operational_calibration.yaml`
- cf1b09070620bcf9d2a15b59269a0bd64ace65e67cbbaa80ba994b9bb8a75923  `tests/test_native_observer_failures.py`
- cf5feb85bafc278f38fbcdbe97fabace65c26a443399145c682b55cef6fc9b2f  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-wal-identity-accounting-20261204/plan.json`
- 98902d0818e63a46ca1804b451632d0d1764dd1c2d8918e47cbb05a149c0930c  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-real-disk-reserve-20261203/plan.json`
