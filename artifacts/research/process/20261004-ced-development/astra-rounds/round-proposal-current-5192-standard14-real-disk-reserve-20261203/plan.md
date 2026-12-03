# Standard-14 单节点真实磁盘余量修订

GPT-6.2 Astra · 仅计划

1. 首调用exact5自然0；完整193自然worker1、outer0，16件R07回调原件已运输。正式读者在要求成功处拒绝，保留原stderr。新私有诊断reader须两次从原wire/原件读回：193有序、其中192完整通过；唯一目标的setup/teardown与call失败、JUnit身份及精确RuntimeError: BudgetExceeded: disk free-space reserve would be violated相符。独立校验原五组所有16件及现有exact5回执。负控拒错节点、第二失败、skip、缺任一回调或摘要冲突；原读回不记全绿。

2. 唯一补测 tests/test_protocol_generation_sources.py::test_actual_path_wires_existing_detached_hooks_without_real_backend，沿原 pytest flags/插件与同代5b93a70d、generation 1b8818484b665c5153fb94b5d4c782d6b10b1b288c7a8eddea0fa86e19fcc6d0。测试经 fixture inputs/recovery→_run_physical 直接调用，原CPU替身禁止MuJoCoBackend.initialize，绕开的是测试原来就未调用的外层 execute/renderer_exclusive 路径。该节点本身不要求真实R07叶可写；保留原外层G1独占、预检camera只读三锁自持，无需新增R07写授权。保留隔离Git、loopback-only、空vault、零付费/硬件，独占资源。真实执行不得改BUDGETS、disk_usage、retained_bytes或测试替身。

3. 原Budget.check要求真实free≥10GiB+当时retained，另有限2GiB retained上限；1GiB tmpfs不可能满足。旧成功节点目录实量22个文件、12,876,892 B，最大3,167,337 B，逐文件保存大小。仅为旧留存，不能当峰值。新建独占0700宿主目录，限选定单节点的pytest basetemp子树（在挂载前确证原pytest对已存在mountpoint的清理语义，优先把该私有宿主目录bind在父位置并让pytest在其下新建未挂载的basetemp叶；若需变更 --basetemp 仅允许该绝对路径映射，留argv双边）。其余 /tmp、/trial-out 等用原有受限tmpfs。禁止暴露整个宿主/tmp、cache或源；对外界只允许这个新空目录可写，进出检查symlink、mountinfo、dev/inode。需要权限时仅申请命名scratch叶和固定离线命令；拒绝即封存。

4. 预算建议：独立自有scratch峰值上限64MiB/128文件，单文件8MiB。先在相同FS/同挂载用无业务正反控实证容量。可用硬项目配额仅在其不扭曲产品实际statvfs≥10GiB+retained时采用。另一可证方案：通过固定输出拓扑与对宿主scratch可新建的路径/文件数强制上界，加RLIMIT_FSIZE，计算二者乘积及每文件块/目录开销并按硬上界全额计费；若采用只读目录+事先创建文件，需证明 pytest、原独占创建语义不受影响，否则放弃。普通目录隔离、RLIMIT_FSIZE单独或轮询都不是总量硬上界。若仅监控式开发准入，需审定精确单节点与fixtures写点/有限循环、允许文件/尺寸（含临时与pytest控制文件）、保守最大增量，并独立证实可观察的停止时延及增量足以保持保底。否则不得放行。监控以≤100ms轮询statvfs、allocated blocks/entries与进程树；48MiB预警即停并回收等待，保留64MiB止损余量。证据必须区分已强制的上限及估算。

5. 计划时宿主空14,049,873,920 B，不能直接视为准入。前置对宿主/child output路径实读f_bavail*f_frsize、df/设备；确认与宿主同一真实物理盘。两端须有10GiB+256MiB+拟证自有增量+最大当次保留空间：在未得到更紧证明时按原retained上限2GiB预留。30GiB累计使用重扫（包含已有证据、原tmpfs与新增最坏独占开销），避免重复计算保留空间与实际写入。4GiB cgroup/零swap/原CPU和超时；全程独立记录双边free、进程CPU/时间、scratch占用，达到限制或剩余不能证明时停止。无合格有界路径时只报告资源阻塞，不扩大宿主写面，长片待互斥资源释放后可独立继续。

6. 先走无业务挂载/真实写容量/阈值响应/零越界/父wait控制，再仅一次单节点，节点须真实重建9个teacher动作、reset_step=0、物理观测行数一致、第一command_seq=1、独立outcome成功且真实后端初始化未被调用。新私有raw归档、原子输出与双冷读，同代三Git前后、内外自然退出、精确collected/JUnit/阶段全部通过。以三个分开的调用标识记账（exact5正控，初次193中192通过，单点补测1通过）。仅后两者成功闭合才认同代193唯一节点覆盖，原首次完整片仍exit1。禁止重跑其余192，或把CPU fixture当真实机器人或云证据。 单节点业务payload只保留 collected/physical-terminal.json、collected/source/attempt.json 的真实字节与摘要，并验证均为私有输出普通文件；历史分别1143 B、607 B，仅校准限额。其他案例输出仅列明确允许的文件名、大小及必要摘要；不重复复制12.9 MB目录。

## 输入 SHA256

- af92ca24e0f5395cffbc53b2735a11e97699c6fe23a576c5e75a19045659764d  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-r07-development-01/workflow-failure.json`
- 89aef18a33ef6cb839a2b66b711815a0f675446028d26f6801e0593218836eca  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-r07-development-01/standard-14/verified-cold-a.stderr`
- 111d2410ac86cd236b6b3fd76d76aa02d98306a910d8860a358696a11a2c862d  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-r07-development-01/standard-14/transport-verified.json`
- c55d2b2c0dd5d45777ed3fcaa573f26020c42355d8b2910219c13b12df7d64df  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-r07-development-01/standard-14/outer-wait.json`
- 46a583e79ffff972b7d5d83cb42598cb953456d8eafbbfea0c16d698d6b3a946  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-r07-development-01/exact/verified-cold-a.json`
- 68eb18753457ff48ed063637d535ca3af677276fa1813a16a0297f7a8956dd88  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard14-r07-readonly-replay-01/standard-14/start.json`
- 22a9fecbd42d27ddce29343afd7c53984769f455a93cf0548fe558a119630f73  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard14-r07-readonly-replay-01/standard-14/selectors.txt`
- 8f5faee413c5f8fe4cb99f9d243714140282951b7c7353adb03518fb2ebc92ab  `/tmp/bigsmall-standard10-bounded-driver-01/launch_standard14_r07.py`
- 6c969c3bd5544fd074f89b55d41d52995b270d8cef3530d7de7e84f93aa27b2f  `/tmp/bigsmall-standard10-bounded-driver-01/read_standard14_r07.py`
- 625a1911109320df96717055544abddd7cf5ec90199e6a4537d502e67f16e8e5  `tests/test_protocol_generation_sources.py`
- d824491948c598e90e51f338ad108beccf7a3170ea7f106ffe0e6128ca3f544e  `tests/test_protocol_evidence_generation.py`
- 10883ac533a86b727d6510619877c4b3a9e7ac7c0aa138c8d4eb1c48d4ece068  `src/cloud_edge_robot_arm/research/protocol_generation.py`
- d6558a2fb731020d3b244d756c41a8469d4547f15823b5b88b6563fd4682dfcb  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/whole-generation-collection-01/generation-identity.cold-a.json`
- 61b9b59fc746812c54fdc5782def4e6fa3dc5651d2b9d90e41d40941be198bfa  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-same-generation-standard14-r07-20261203/plan.json`
- 5b0a8d092a0add155402b04ca9adb619ae2f92b92ab85021e6a091e8e8b2cf95  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-r07-development-01/standard-14/evidence/junit.xml`
- 91f9c989b754aa211195bed9dc3691bdccc5b8392ddb79224ca661735d93ed19  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-r07-development-01/standard-14/evidence/phases.jsonl`
- d1e903976e435765837a2f3ed3d593d6f9aa1422a695a4de1568187f5a8bc377  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-r07-development-01/standard-14/evidence/worker-wait.json`
- 56539b8c71e74cd0bc28b51ab172cb8db9c4959b2e2aef2740903b851336580b  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-r07-development-01/standard-14/evidence/collected.json`
- 5dd79eab06ea15d1015931c6a24c5018bcb2c13d3d516373abc6c86f6a1b871c  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-r07-development-01/standard-14/evidence/pytest-command.json`
- 5c4778401a180164d8bbf3ec51a867546e879fcb44f5553fdc928f6ec77cb3e5  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-r07-development-01/standard-14/evidence/r07-index.json`
- 4971e1ea25db745f8cb8ef72428315c8f04708315891100892a5e7f2bb0dc3ab  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-r07-development-01/standard-14/evidence/lock-mount.json`
- d12f794de78fb0eb8b503ad66d56da953b81f6b0e91abc71aa0f78558cf9bac3  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-r07-development-01/standard-14/evidence/r07-01.raw`
- 1aef9738984dab44ab73efc403b4efd2aca556e90ed1b1ebe905dd1d048b5214  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-r07-development-01/standard-14/evidence/r07-02.raw`
- 4a9b329d446b331d2af35f835f9fe57daee7a09159a2999d1b736c39188b577b  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-r07-development-01/standard-14/evidence/r07-03.raw`
- 92399db31ec469e89abcb062224cd620507e22a94e5ed0a907377c84daeda142  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-r07-development-01/standard-14/evidence/r07-04.raw`
- d213952052e7e3a77f975fb45c5c4111edbc4a54433961bd3e8a2705a890b8cb  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-r07-development-01/standard-14/evidence/r07-05.raw`
- 473b6f31267bd94f55ccb374550e6dc250d82d84389f7346d507618b30b4e06b  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-r07-development-01/standard-14/evidence/r07-06.raw`
- 4a9b329d446b331d2af35f835f9fe57daee7a09159a2999d1b736c39188b577b  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-r07-development-01/standard-14/evidence/r07-07.raw`
- b3a2f2cde9236a9b37754d642f32580939924aa05f9e5a6b1ac711eb1a7fc244  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-r07-development-01/standard-14/evidence/r07-08.raw`
- f72dd8a2834a110dac057724feba9c5f88c358c0a5f20f1360474d9dd4d4c336  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-r07-development-01/standard-14/evidence/r07-09.raw`
- 490c2079347659313af4156319afa6ec75cabfec6183a86baa1c6c0cf05381a5  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-r07-development-01/standard-14/evidence/r07-10.raw`
- 4a9b329d446b331d2af35f835f9fe57daee7a09159a2999d1b736c39188b577b  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-r07-development-01/standard-14/evidence/r07-11.raw`
- 8f9a728a3dd88644d9d82eb149b7ba32f2900ac4285261a3368e0ab4b4e5a1cd  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-r07-development-01/standard-14/evidence/r07-12.raw`
- 791b4bbbdc0de9f8cdb5f0c0e8557eb41d6e6db11c1a12aaded9df539976c521  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-r07-development-01/standard-14/evidence/r07-13.raw`
- 53ee66e606a4bd1914a87860350ca21a892d4b81397873efd591a6c714ed805c  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-r07-development-01/standard-14/evidence/r07-14.raw`
- 88aca55dda0e1cc8a8859235c739c53b142195eb8786fd49202dfc6eba8fc712  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-r07-development-01/standard-14/evidence/r07-15.raw`
- 212be4b086de09a66c2c0dafbe88b9bf38eeb8638bddaf1de1583a8fa603240c  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-r07-development-01/standard-14/evidence/r07-16.raw`
