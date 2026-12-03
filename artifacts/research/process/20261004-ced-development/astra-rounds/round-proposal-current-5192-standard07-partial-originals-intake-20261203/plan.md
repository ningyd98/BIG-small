# Standard-07 部分原件诊断与独立分片续跑

GPT-6.2 Astra · 仅计划

1. 冻结 epoch01：01为192通过6跳过，02/05/06分别187/197/196通过；07真实181项，179通过2失败，业务退出1且运输自然0，前后Git一致。两个节点已成功读collection-result.json，下一次 regular() 对 originals/partial-originals.json 拒绝。异常没有区分不存在、非普通或词法符号链接；此前 pytest.raises(RuntimeError) 也可能捕获比预期更早的异常。旧/tmp随namespace退出，没有证据能确定原始owner错误。 配置 free_disk_min_bytes=34,359,738,368。run_from_worker 先 check_active/check_sources，再对 live.output 的实际自由空间执行硬检查，随后才创建backend/recorder；1 GiB tmpfs必然无法通过，07最后轮询仅剩628,908,032 B。优先静态确认此门及同挂载statvfs；原首错仍须查看真实result才能区分更早的检查。双节点有界诊断只为取得首错及缺件证据，不期望到达reset或修复两项。没有合法32GiB容量时将两项记录为该环境不具备准入条件；禁止伪造disk_usage、变更policy或放大scratch。09含其他Phase12模拟；不以“有模拟”推定进入此门，核实际调用链后即可独立准入。

2. 固定两个原节点 test_reset_conversion_failure_vetoes_first_step_and_keeps_original 与 test_reset_source_failure_vetoes_first_step_and_keeps_partial（完整模块 tests/test_native_observer_failures.py）。按原顺序、同代1b8818484b665c5153fb94b5d4c782d6b10b1b288c7a8eddea0fa86e19fcc6d0，以固定双节点私有诊断运行原 pytest/插件，原断言和故障注入不变。沿同三库只读Git、空vault、禁出站/paid、软件EGL、独占锁、原CPU、4GiB零swap、1GiB /tmp与1800s。使用原application(tmp_path) prepare_native_calibration 与 from_startup/execute_once；不得用捕获异常后继续执行的替代测试。诊断是独立调用，不覆盖07。

3. 在pytest退出后、该worker namespace拆除前，自身只读打开 /tmp/pytest，按两个冻结函数名规范化前30字符+数字后缀，排除current，要求每项唯一无链接目录。conversion 的 run/ 与 source 各实际已生成 case/run/ 独立核对；未进入的内部case记NOT_REACHED。优先保存 run/collection-result.json 原字节，解析 failures(含phase及primary/secondary)、owner_closure、worker_snapshot.job.error_message、progress、source_generation、render_count_status、lifecycle_links 和状态。以lstat逐分量区分缺失/非普通/链接，不跟随；仅提取可用的 collection-body-result.json、originals/inventory.json、originals/partial-originals.json 以及该原索引显式引用的受控 frames/ 普通文件。索引缺失时只取实际目录名/文件stem、类型、大小与受限清单，不推定它们与某个帧关联。拒绝路径穿越、越权链接/重复、动态泛目录收集。每普通JSON≤4MiB，至多32个源文件、总payload≤16MiB，超过即留有界错误/元数据并标证据不完整；同目录不存在时保存单独缺失回执。保存双流、阶段、双wait及文件摘要；通过小型缺失/链接/错源/截断/有效原件负控验证。

4. 两次冷读比较真实owner首错、secondary、reset进度、recorder是否建立/终结及partial保存时机。conversion 预期零步、两render、ABORTED ACQUISITION和原错误；source按原camera/observer/audit/write/clean分支及实际到达位置判定。比对冻结配置/模型/XML、测试辅助及导入路径与历史代已签原件，核权限/只读写面/未跟踪依赖；只在具体原件证明时归因。重复失败或未复现均保存，未知继续未知，不改 regular/load_json、产品、源权限、断言或制作缺失 JSON。查得新产品或夹具根因时另立Astra修复；最终重新验收07需明确调用边界。

5. 独立续跑：18片选择器逐模块对五个直接依赖标识做静态检查，全部零直接命中（plan.json列模块）。这不排除动态或间接依赖；执行前沿冻结根复核检测结果、import/fixture传递链、共用conftest及运行时配置；任何实际共享触发条件未排除的完整片暂缓，禁止从该片剔除节点。经审查无影响的片可在原顺序09/11/12/13/15/16/17/18/19/20/21/22/23/24/26/27/28/29独立执行，不要求07修复先行。后继私有launcher/reader静态锁定每片原hash/count/tag与新epoch输出，仅允许未启动片；绝不写旧batch-terminal。共用独占CPU/渲染资源时与双节点诊断、特殊批串行。

6. 后继先独立原 inside preflight（三锁由camera自取），每片原inside/selector/pytest参数、两锁、限额、真实双wait、三Git、资源及双冷读不变。每片前复算30GiB总额/10GiB物理保底/256MiB波动；stage/transport严格固定标签。继续核每个通过、skip/失败及未运行节点。共享根因只暂停受影响片，共享安全设施异常则停用该设施；不以旧代或诊断结果回填。03/04/25按已冻结独立计划在资源释放后运行，无正式G1授权前置。

## 冻结输入 SHA256

- e3b3998bdb0c1eb72bbe7f42025ef7cfdda06a330d0fef8ab61ac59d912718fd  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-batch-development-01/workflow-failure.json`
- 2300c87a53785c5c84f2284e6746c1c85d0ea854ba014c655af9ccfdd6d0ab6c  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-batch-development-01/standard-07/terminal-verified.json`
- 1bffb753de8fdca075718b9512dacd8f82756d0dff672182593ed170d5bc6adb  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-batch-development-01/standard-07/verified-cold-a.json`
- 1bffb753de8fdca075718b9512dacd8f82756d0dff672182593ed170d5bc6adb  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-batch-development-01/standard-07/verified-cold-b.json`
- ae93bdb5ab13a07e6680c1d9ebae37bff8cf77f81f170728e38a6031193af70a  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-batch-development-01/standard-07/git-before.json`
- ae93bdb5ab13a07e6680c1d9ebae37bff8cf77f81f170728e38a6031193af70a  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-batch-development-01/standard-07/git-after.json`
- 12ff7a5487165bb267db7f3ff2c4b6aa283de8f5635445e5303040385cb2f3ba  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-batch-development-01/standard-07/evidence/junit.xml`
- e942c4a0e220849bb66d06ba91501509b44f59446708729c7d5ee624ab804074  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-batch-development-01/standard-07/evidence/phases.jsonl`
- 7bd272133b84ac415da5c79ed54fa0775fd7acd0317c46b3519ad7b7b3b7322e  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-batch-development-01/standard-07/evidence/stdout`
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-batch-development-01/standard-07/evidence/stderr`
- a356250674aa1fe3252d2e4e09bbe6f9ebe48b22b2961b0772641cbd09e8a650  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-batch-development-01/standard-07/evidence/worker-wait.json`
- bb5aea241681e9746fb75a21cbc81b5899b4c27697441ad82a7fa58bf31e628c  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-batch-development-01/standard-07/evidence/pytest-command.json`
- f6af5c39db87f11b892138e576eac7cc82c8cecbbe93af379831892286f16134  `/tmp/bigsmall-standard10-bounded-driver-01/launch_standard_batch.py`
- 1ee892acefe3df9d73a7a3da14988932449e3e006dd123bf0b0231411ea277ae  `/tmp/bigsmall-standard10-bounded-driver-01/read_standard_batch.py`
- 4ae1120ef15c2656e63e9654bbd912e644fb4245fdbcb659b60f40cb58d04b1e  `/tmp/bigsmall-standard10-bounded-driver-01/run_standard_batch_worker.py`
- 4c6e433f3b7c95fcff8ec67a1432a6a572a59ef900a2bd34152c931bcae2849a  `/tmp/bigsmall-standard10-bounded-driver-01/standard_batch_config.py`
- 6db47f02b5d978e9bf05a690013a8d5cf31cefeeebe36f582fdd943f5a7bc7c9  `/tmp/bigsmall-standard10-bounded-driver-01/standard_batch_wire.py`
- cf1b09070620bcf9d2a15b59269a0bd64ace65e67cbbaa80ba994b9bb8a75923  `tests/test_native_observer_failures.py`
- ea1d7f5ba9f317b6ec1e8a7235aa679d5a89d521161dd6c40d68fe8b09e8bff0  `tests/test_native_collection_authority.py`
- b670996d36826e3ad303459dd55b89f67f6c6f52a4b4e67392eacde2ee916d0e  `src/cloud_edge_robot_arm/research/native_collection_application.py`
- 9db611d7685948629e740f165f20347016a92fa9b908f961bb790a7d23387324  `src/cloud_edge_robot_arm/research/native_full_horizon_recorder.py`
- 48468d8f7b00b75a794b2579f604f39cebb69d38dccdced6b8f3f7ebec96b6a2  `src/cloud_edge_robot_arm/research/native_calibration_collection.py`
- db0682200859b004127aadd853e1bb0e511da564f9b955c58b4afc795dd53514  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/manifest.json`
- a4e97d441667090672fa9400f027cb78344132fb98b8330f335c7aaaa1fe94a9  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-07/selectors.txt`
- d6558a2fb731020d3b244d756c41a8469d4547f15823b5b88b6563fd4682dfcb  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/whole-generation-collection-01/generation-identity.cold-a.json`
- 57549bfb47e4540f2fa9cd94a6fd358b7af92c146e5072648fb722bd9fc1034e  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-same-generation-standard-batch-20261203/plan.json`
- ebf6ece998627bc77840b8dc5e98f1a18c2e9676c69715d0a621d61d8513fa08  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-09/selectors.txt`
- 948d038e1f37d2993cc01b51e3b044becb669f7b0d5a8b06ae0249bf8fb30033  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-11/selectors.txt`
- 1b90ccadf41cd855827dcf098a1977013637238b7a715bba8ffafd50330ed1cc  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-12/selectors.txt`
- 2f3651e811f40e1906cf33815d57a631fcff9fd7add0b3e68d2e04209344d55c  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-13/selectors.txt`
- b0df1b1750534b2a3a167fbe728a3e2accdc3065d5df2bd137ead92ceb84c9ba  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-15/selectors.txt`
- 73aa849679a6683a36b73402a90effb56b5882c1d6de91fb2f6e0c90cdd5fae5  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-16/selectors.txt`
- 27fb0dd83ee0694d4248dd866539b209a82a8ed907203bafc16412bf61a998c1  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-17/selectors.txt`
- eaea74ef210fe8dc5820856fc39f04cff18f76f1850ee17e3a9503f30043f654  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-18/selectors.txt`
- eff02c31eee24e8d19f98fed3b2884b02052c9c0f2292bd1ee5ff47e5340d945  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-19/selectors.txt`
- 626f7c71e7cd29b47bb5a9e41795ef8b887e4fcc394ab09b9976f70b63717024  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-20/selectors.txt`
- 20b190751a65ca5ee59b5dd720131eab804c445d164988da5e5865bad8c1e7a5  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-21/selectors.txt`
- 9e88ba230cf5ae2c54d7792df957a657797833409c98c22c1df43f327a4e7724  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-22/selectors.txt`
- 2c3879f054f8936337f36f8a741b5f9b1211f571c47b7a95482eea22a3040737  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-23/selectors.txt`
- f6b6f5d02df53f4e28136823b67da22c4402ed532e4d8d3c6d32f94e52c34488  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-24/selectors.txt`
- 79a941487105639ded583f4327f8a9d1ab74c776c191cf354d08b64daf45a377  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-26/selectors.txt`
- 5d65de950b7c4db9da7908d3c69303ba776c2b03827b4307f7b2b5df840d37f5  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-27/selectors.txt`
- 77b7a101450b54573abfe433cd235bec95a9713c371eb054306acb1fbfa68d71  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-28/selectors.txt`
- 70eb7cf0ac3c87268bcc454c695f8282991334e5278209d37c9c0b3714fcec3b  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-29/selectors.txt`
- fe0b6c417eefce9fcec46392489369d8e9b07e23a29ae9f905aed1d16549a120  `configs/research/native_operational_calibration.yaml`
- 719424053bc6b5aefd8c192492840aa60ea1ed2d2be18329e8d220df54518e82  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-batch-development-01/standard-07/evidence/resource-progress.jsonl`
