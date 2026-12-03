# 三个专用环境分片的新代执行计划

GPT-6.2 Astra · 仅计划

1. 新代 1b8818484b665c5153fb94b5d4c782d6b10b1b288c7a8eddea0fa86e19fcc6d0，产品5b93a70dc615305771e73e5f395c9bd41c74d6f6。固定03→04→25，184+175+166=525项。通用批仍执行，仅在其自然释放共享锁、CPU及容量后按本计划串行启动；原批出现独立失败时也须证明资源与来源隔离。保留历史182pass+2skip/175pass/166pass，仅作配置参考。

2. 新增私有具名三片 config/launcher/worker/reader，不改通用批或冻结入口。沿用原 inside label /trial-out/label、原pytest插件与argv，只有junitxml及@selector物理前缀映射。0700专用目录在子沙箱的stage创建。03设置R413_STAGE_DIR=<stage>/r413；04设置BIGSMALL_R223_RESOURCE_ROOT=<stage>/r223-resources及BIGSMALL_R223_CASE_ROOT=<stage>/r223-cases；25设置BIGSMALL_R158_COMMAND=session_init_green及BIGSMALL_R158_T2_RESOURCE_DIR=<stage>/r319。禁止宿主同名目录回退。04、25都经冻结 tests.test_operational_runtime_closure 的真实观察器；25还读取同代operational_lease.py/worker.py的source pins。03用冻结guarded_execution_v1、原模型/模拟后端，检查imports及资源路径来自冻结根。缺件拒绝，不注入替代模型。

3. 03保留actual-diagnostic全部11文件；result PASS、真实MuJoCo两步、operations恰两个PHYSICS END与零CAPTURE、三项预期拒绝及空主次错误，资格UNKNOWN。04保存9组按nodeid SHA256命名的两份原JSON；独立按原9节点核后端/顺序/第二连接、原资源/cleanup与observers_restored、行为完成。25保留真实constructor节点对应一份R319资源回执，核command、nodeid、真实单次CPU poll、构造与worker/session绑定、清理和观察器恢复。对测试只在tmp中计算的字段按原断言与阶段证据标注，不宣称未输出的字段出现在持久回执。

4. 历史实测目录如下表；04最大39,283,902 B合计，约37.46MiB，另有pytest原件与封包开销。保留64MiB trial-out、现行48MiB总payload、52MiB wire。每片先用历史原件、原媒体和新增定名协议在私有输出实算一次原件及元数据开销；历史每个专用文件均<4MiB，候选每件上限4MiB，总预算与普通文件限额同时生效。历史样本满足时才准入，不能视为未来上界。按附表完整相对路径白名单保存实际逐字数据、大小、SHA，独立冷读回算；保留目录结构或可逆逐字映射，禁止任意递归打包、符号/硬链接跨界、未知文件、目录替身、额外索引或丢块。测试跳过只按真实JUnit和原因；预期producer无证绝不宣称该片证据完整。超限停止封存原因，绝不截短或改阈值。用历史包正控、错节点、串片、空件/缺件、穿越、错摘要、体积溢出与截断负控。

5. 每轮先同三库Git namespace、hash/selector/environment、通用软件preflight真实camera三锁自持；每片开始前复核同代与当场完整计费、结束后独立Git检查。业务串行持原头两锁且无预检期间嵌套，标准CPU、1800s、独立1GiB tmpfs、4GiB cgroup/零swap/512任务。明确保留raw持久化和复制瞬间所需预算；累计≤30GiB、最低10GiB物理保底及256MiB波动。逐片记录tmpfs/inode/峰值、设备及锁身份、EOF、内外wait、stdout/stderr。本机软件EGL/禁网禁付费、无真实机器人，原模拟运动守卫、测试assert、PID时序均沿用。

6. 两次独立冷读逐件验证特殊证据和原JUnit/phase/collected有序唯一节点；分别报告pass、skip及原因、fail、notrun。若前批4076和本批525均取齐，可累计4807/5192已覆盖（含单独报告的skip）；剩余08(190)、14(193)、两个UTC(各1)共385另轮。新根因保留原件、暂停受影响片并另立Astra，不扩大正式科研结论。

## 历史专用产物实测

|分片|目录|文件数|实际字节|最大单件字节|
|---|---|---:|---:|---:|
|standard-03|r413|11|108097|67981|
|standard-04|r223-resources|9|26739613|3883557|
|standard-04|r223-cases|9|12544289|1825376|
|standard-25|r319|1|206016|206016|

逐文件路径、字节数及允许的导出清单见同目录 plan.json。

## 输入 SHA256

- d1c52e1279e15e8a4902523d7663eb1846e7862ee0c2ff401763344d2ab322fd  `/tmp/bigsmall-5192-external-tools-qhee69gk/tool-closure/astra-rounds/round-proposal-current-5192-full-regression-20261203/run_suite.py`
- db0682200859b004127aadd853e1bb0e511da564f9b955c58b4afc795dd53514  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/manifest.json`
- f244849c46b0215ba49272488b60dc9342e8fcd0fed9b64a66f71a399c276235  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/frozen-collection-reference.json`
- d6558a2fb731020d3b244d756c41a8469d4547f15823b5b88b6563fd4682dfcb  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/whole-generation-collection-01/generation-identity.cold-a.json`
- b076afec57667ab7f05beee245dd18c621c19eeb28969b35b4dbb0529d5f8c86  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/fixture-order-development-02/verified-cold-a.json`
- f6af5c39db87f11b892138e576eac7cc82c8cecbbe93af379831892286f16134  `/tmp/bigsmall-standard10-bounded-driver-01/launch_standard_batch.py`
- 4ae1120ef15c2656e63e9654bbd912e644fb4245fdbcb659b60f40cb58d04b1e  `/tmp/bigsmall-standard10-bounded-driver-01/run_standard_batch_worker.py`
- 4c6e433f3b7c95fcff8ec67a1432a6a572a59ef900a2bd34152c931bcae2849a  `/tmp/bigsmall-standard10-bounded-driver-01/standard_batch_config.py`
- 6db47f02b5d978e9bf05a690013a8d5cf31cefeeebe36f582fdd943f5a7bc7c9  `/tmp/bigsmall-standard10-bounded-driver-01/standard_batch_wire.py`
- 1ee892acefe3df9d73a7a3da14988932449e3e006dd123bf0b0231411ea277ae  `/tmp/bigsmall-standard10-bounded-driver-01/read_standard_batch.py`
- dad8b0bb3fa22797efc3d061971642799dc20162b914d357ef6b00a7485178c5  `/tmp/bigsmall-standard10-bounded-driver-01/verify_suffix_git_namespace.py`
- 92d28253062dbe69a54b763a2cae4c335778aaa66049436756b92d903d94908e  `tests/test_guarded_execution_v1.py`
- 106fdeaaa0ff47cb0584fa6f79e1a0e8afef82bc58622b618717cd88a6038e14  `tests/test_local_public_writer_binding_race.py`
- 944651b7b7e16a35e873b8be53209917ad4d995c7487f8559868b2e36293c246  `tests/test_t2_session_initialization.py`
- 4faa09f6701241acd2316571595ff023a636653ccd3356f3133276efc4806440  `tests/test_operational_runtime_closure.py`
- 368f5f9412fecac227161d288034366d9536cda373dd1e8fc175b45d102d33dc  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-03/selectors.txt`
- d603a7b782240f07087a4e8132efe782c913f8afa0255fc623179b6cc90ec621  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-03/pytest-command.json`
- cd0c6bdcee8127416817e0e1165a558b929e6273ff532569c76648b802bbecd3  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-03/start.json`
- bb03d4c867c0fde50a4964bc37201514a1382be2ea0e2ad09924745a8877ec9b  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-03/terminal.json`
- 8348aa8aff3d48c3694f090c45237f5d3a222c96a04f3565d6b99b91dbf5a434  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-04/selectors.txt`
- 06e19d52fa0679ee1aa64b6ab028321688a34652f8778b9ee005e827afc474b3  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-04/pytest-command.json`
- 6a8b76688e81e9d20f4cea7afb06cb774d5fb4e50e14582215712cd81d59b1f9  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-04/start.json`
- 55460308f85dd0a05bdde7627265462180ffeda6bb0586ba89f8105bc61a8116  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-04/terminal.json`
- 4d77f53c910af9a02bf47d427b3a624f6b3f222f9120f54bb8cd76ce80a46d11  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-25/selectors.txt`
- da5c5ccb75af20b77d9304273072a5b34d9dcc68e68678e65f523779befa5334  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-25/pytest-command.json`
- 6c157e1ae38e284593d48f14ddadf4d428fe9978ce5a806552a2e1590be55f88  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-25/start.json`
- eddbfa9b4db8a75de118ff8d9a99547aeda354c9f80b6cd7e91fcf10194b43e2  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-25/terminal.json`
