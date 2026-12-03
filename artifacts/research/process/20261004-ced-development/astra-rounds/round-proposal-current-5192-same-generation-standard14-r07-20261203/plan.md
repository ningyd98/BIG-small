# Standard-14 同代 R07 锁与回调验证

GPT-6.2 Astra · 仅计划

1. 旧193项首次190通过、3失败；R07 original renderer.lock 以追加模式打开遇EROFS，两项弱断言亦可误绿。旧代 exact5/full193 实际修复只用于证明配方。新代1b8818484b665c5153fb94b5d4c782d6b10b1b288c7a8eddea0fa86e19fcc6d0、产品5b93a70dc615305771e73e5f395c9bd41c74d6f6，本片193尚待执行。07受32GiB准入限制的两项独立处理。待现有业务释放CPU/全部有关锁，检查原进程终态与真实锁状态；08和两个UTC另案。

2. 新私有 launcher/worker 仅固定 preflight、互斥正反控、exact五节点、原序full193及唯一输出根。签收原selector和原五项；子命令仍调用冻结 inside standard-14 /trial-out/standard-14 <父netns>，两次单独沙箱分别挂对应只读selector，其他pytest参数、插件、源/模型/角色/凭据策略不动。先做同代三库Git namespace的HEAD/tree/index/递归clean核验，运行前后保存独立结果。通用 preflight 只读三锁，由camera自取；后续业务外层仅持LOCKS[0]即G1，R07由producer自己获取。保持软件EGL、无真实机器人/云调用、隔离无出站。

3. 沿旧 replay_r07.mount_args 仅为需要producer的控制与业务改一个精确叶子：在三库/源只读挂载以及通用三把锁bind完成后，使原宿主 R07/producer/renderer.lock 单文件成为目标叶子唯一最终rw mount。禁止复用通用只读叶覆盖此rw挂载；不得绑定其父目录为可写。记录并预审完整argv和mountinfo，逐一甄别可写面：私有tmpfs与/proc等系统挂载独立，宿主可写文件只允许原锁；输出仅受限传输。无符号链接，锁device 66309/inode 56235981/0字节及空SHA；打开后fstat匹配，parent、producer source、源码树只读，非破坏性WRONLY探针须得EROFS。核锁模式/字节/摘要和身份前后相等，源码Git不变。若沙箱需要审批，只提交该固定叶及受限命令请求，不申请其他host写面；审批拒绝或绑定不符停此片，不用私有锁替代。

4. 在同真实叶子先复演原holder独立进程拿独占锁、得到held握手，producer.renderer_exclusive须给原busy BudgetExceeded；显式release并wait holder自然0后，同一producer应可获得锁。逐次核mount/身份、释放与双wait。对照通过后先原五节点真实pytest及原件读回，再full193；full须自身再生成全部五组原件，exact不计第二份覆盖、不替代full。193业务1800s、原standard CPU；不并行测试。

5. worker在pytest退出后 namespace销毁前检查 /tmp/pytest，仅按冻结 r07_evidence.callbacks 的五种实际目录模式匹配唯一真实目录；保留源目录名供缺失attempt路径重建，拒 current链接/歧义。五组均保存 result.json/execution-plan.json；exception、no_fault、budget另各保存raw-observations.jsonl、protocol/allocations/recovery-0002-attempt-1.json，证明没有another及多余allocation；另两组按原判断记录缺件状态。16份固定原件逐字、逻辑路径、大小、摘要，受限只读逐段禁止链接。新证据协议限定阶段和模式，不接受泛目录。先用历史五组可得物料做体积预检（仅历史摘要不可冒充原件），专用单件最大4MiB且总16MiB；总payload≤48MiB/wire≤52MiB、trial-out 64MiB。在测试结束前后留资源/余量/传输完整记录；未生成、超限或截断即失败。

6. 两次新进程按冻结callback_result逐一核实：全部FAILED/proof空、分母200、attempt=1、provider_calls和隐式重试=0、g4未测；exception为actual teacher failed，budget为wall budget exceeded，successor_cpu_failure为CPU_ONLY_NO_PHYSICAL_CALL且attempted=2；no_fault/fake_success须精确缺失source/attempt.json与各自diagnostics；前三组按计划身份、故障参数、step0原行与SHA及分配原件验证。将假绿（EROFS、未进回调、无原件、锁忙错认成功）作为负控。验证真实193个唯一JUnit节点与阶段原序、双wait自然0、Git前后相等，资源和互斥收据完备；成功只计本代193个软件节点。

7. 预检时实测当日可用空间（规划参考约14.2GB），累计计费≤30GiB、保底10GiB与256MiB波动；包含两次证据导出、每阶段私有tmpfs、当前留存，逐阶段重算。保持1GiB /tmp、4GiB cgroup/零swap、512任务。发生额外依赖、冲突、审批阻断或异常退出时留原件、注明实际阶段与未执行分母，暂停受影响任务。

## 冻结输入 SHA256

- bc2360c3cb9931f9638c9016670dc207034273b9c6b9b70dcdad3ec0c800e17f  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard14-r07-readonly-lock-20261203/plan.md`
- 0e874f9b6e2b13a4c136a62c169ebeb0c8b1d1023985a6888874cc43f53b95d2  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard14-r07-readonly-lock-20261203/plan.json`
- 1b3b6fc4f1c6566adda99093b5ba6d8ba067557a5405f112748b488cb7ea872b  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard14-r07-readonly-lock-20261203/replay_r07.py`
- 6c5064a14e5f4302bd2573c691a78036446db2dc126c86f60028eec797afd879  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard14-r07-readonly-lock-20261203/r07_evidence.py`
- aeaa7ea56981c3ee1ccd87afe8e5bbb7654e4d8eda8ee0b57d403664e44e8975  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard14-r07-readonly-lock-20261203/read_r07_recovery.py`
- 2fc540c7b82202ea9a7a5a44bef42af8be5799a65a4328dc26d06d03cebd28e0  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard14-r07-readonly-lock-20261203/step-report.md`
- e636a864c7d97864e536f353e2fb37c956e90231854024345edb2e22ad065892  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard14-r07-readonly-replay-01/full-verification.json`
- ab1f8ce8a8c2d9f59b824e7e2b0a19d3105257cb1e795de2841f76ccb02a0075  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard14-r07-readonly-replay-01/exact-verification.json`
- 9ecd386b7e8e5e78e218bbafe19d74ccfa099d43372fce80d82dcf95390e56af  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard14-r07-readonly-replay-01/admission.json`
- 30347a6f93dccc5b5411848f0b2e939465ae57b4f4ae7924e36b1c79ee0a7061  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard14-r07-readonly-replay-01/holder-terminal.json`
- 97e46f705a267f8dbabd89046a1c7b6aa1253edd1c5a2cc7140d44fd9976dfab  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard14-r07-readonly-replay-01/suite-terminal.json`
- 3ea3273444ea1382e929adeb03ad5b02d4b2acf117e8d05a42bac925266af932  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard14-r07-readonly-replay-01/standard-14/lock-mount.json`
- f4214b47db58ea44eb596b067c0de7ac296fdab8764e78a8d55a0063a57c40ec  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard14-r07-readonly-replay-01/standard-14/pytest-command.json`
- db6fac0cfd5b65411425caffb6333625c4a20f22ecc2005ecc33bdcbd3205229  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard14-r07-readonly-replay-01/standard-14/terminal.json`
- 52e6b62ac11c65c5a18a5c4dad7b9d81d196cfadc13bd3cc3f18ff1f6df99b87  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard14-r07-readonly-replay-01/exact/selectors.txt`
- 22a9fecbd42d27ddce29343afd7c53984769f455a93cf0548fe558a119630f73  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard14-r07-readonly-replay-01/standard-14/selectors.txt`
- bd095ac4de312fa9c8ddb1962837abb2f389a0f8ca3ab5b0b269eaf7b58a272a  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard14-r07-readonly-replay-01/contended/lease.json`
- 40d461bbd5891275eb719709ebd1c94fc808f2db5b84b5a9d5ab19aaadeaf32c  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard14-r07-readonly-replay-01/uncontended/lease.json`
- 22a9fecbd42d27ddce29343afd7c53984769f455a93cf0548fe558a119630f73  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-14/selectors.txt`
- 61247cc7c79a2a1c8cf6bda36fd0b3fe824293a89050a98a0a125ded48a6dbbc  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-14/start.json`
- 40a1ae1d3c48599a6840aafdee4295c5c4f06268304305db563e8bd3fbe0547b  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-14/terminal.json`
- 2c860d12fdc8173e6044f96269b7e524f61e46f8fac9ac3b0f2b105cfa2be88d  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-14/junit.xml`
- d6558a2fb731020d3b244d756c41a8469d4547f15823b5b88b6563fd4682dfcb  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/whole-generation-collection-01/generation-identity.cold-a.json`
- b076afec57667ab7f05beee245dd18c621c19eeb28969b35b4dbb0529d5f8c86  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/fixture-order-development-02/verified-cold-a.json`
- dad8b0bb3fa22797efc3d061971642799dc20162b914d357ef6b00a7485178c5  `/tmp/bigsmall-standard10-bounded-driver-01/verify_suffix_git_namespace.py`
- d1c52e1279e15e8a4902523d7663eb1846e7862ee0c2ff401763344d2ab322fd  `/tmp/bigsmall-5192-external-tools-qhee69gk/tool-closure/astra-rounds/round-proposal-current-5192-full-regression-20261203/run_suite.py`
- 10883ac533a86b727d6510619877c4b3a9e7ac7c0aa138c8d4eb1c48d4ece068  `src/cloud_edge_robot_arm/research/protocol_generation.py`
