# Standard-10 scratch 终态读回与同代后缀执行

GPT-6.2 Astra · 仅计划

1. 冻结首调用原件。worker 7420.848633077 s 后 scratch_limit / exit 2，outer 0、双流 EOF、运输完整。最终轮询剩 10,231,808 B，cgroup 无 OOM；这是1 GiB scratch 余量守卫中止，未证明某次写入返回 ENOSPC。已捕获本次 F20，沿原540行/18项/18 SQLite规则再冷读。#77 补充临时路径因歧义拒绝，其原JUnit及阶段仍有效；禁止重开已退出 namespace。

2. 新私有 terminal reader 仅为这组固定输入加入精确例外。先验收 wire、两层自然终态、真实 collected 顺序。对#1–108要求与selector逐一有序相同、唯一 bigsmall_nodeid、三阶段全passed、JUnit无失败/跳过。唯一末项无子项、无nodeid、time="0.000"、file tests/test_phase12_2_runtime_authenticity.py、line="1273"、classname及name精确等于#109，并且原phases只有#109 setup/passed，#110–194无阶段。将该条保留为未完成。禁止推测其call结果；保留reader行46错误和空cold-a原件。

3. 小型离线负控覆盖无属性但完整三阶段、普通成功终态出现未映射、重复/交换ID、额外残项、错文件/行/时长、漏teardown、已映射但没有三阶段和残项带failure。均应拒绝。正常完整且每项可映射的旧路径须通过。两个新进程冷读相同原件得到一致结果：108通过，86未完成（其中1仅开始、85未开始）。

4. 续跑独立登记同代 1b8818484b665c5153fb94b5d4c782d6b10b1b288c7a8eddea0fa86e19fcc6d0，源码commit 5b93a70dc615305771e73e5f395c9bd41c74d6f6。只从冻结194行原字节截取[108:]，保留末换行，86行 SHA256 8b5b04759b775094808fda34fe7035ec0ae599e33eff40576c44bb6db90f4c5f。以新私有输出路径和只读挂载分别保留父selector和后缀；依旧用原 inside standard-10 /trial-out/standard-10。实查 run_suite.py:333 从该路径取 @selectors.txt，无数量常量；194限制在外层worker:170。派生私有 launcher/worker 仅增加独立后缀模式、精确验证父摘要/有序切片/新摘要、独立目的地和后缀标签，禁止覆盖原路径或宽泛接受任意列表。保持测例、原插件、pytest参数、输出路径 ABI、运输及资源守卫不变。无业务预检拒绝 [109:]、乱序和错代，核原 pytest-command 与生成argv 除 selectors 挂载内容外相同。

5. 运行前重新核 sealed 三库 clean HEAD/index、工具overlay与依赖、两次 generation identity、无同锁在途、原CPU亲和及只回环 netns、软件EGL、零云/硬件。实际计划时磁盘可用14,350,000,128 B、MemAvailable 60,298,520 KiB；首调用 admission 占用29,992,968,192 B，仅作历史。重新扫描所有计费根，新增计费1,346,371,584 B与256MiB余量须落入30GiB，物理剩余须覆盖新增+余量+10GiB，两处inode>4096、可用RAM≥6GiB。核4GiB cgroup/零swap/512任务、全新1GiB /tmp、64MiB trial-out与witness、4MiB shm、时限18000s和外层18420s。若不足记录具体数字并停止。无需清理首调用或扩大额度。

6. 条件满足后一次真实执行有序#109–194。#109原函数重新完整运行 VALIDATION，读 runs/raw_runs.jsonl 的 F16 比较 MOCK/RULE_BASED/OPENAI_COMPATIBLE/OLLAMA，已完成项延迟非固定80；后两者必须未invoke且 BLOCKED_BY_ENV，保留原fixture及其全部断言。后缀没有#75 F20，原监护照常记录自身未捕获；引用首调用真实F20，禁止复制为续跑产出。保留独立 collection/完整 argv、环境、两层wait、阶段、JUnit、限额和transport、运行前后Git状态。再碰scratch或其他意外则按真实终态停止，不循环/自动重启。

7. 仅在两份独立冷读证明首调用108和同代后缀86均有匹配的完整三阶段与JUnit、后缀自然成功、二者按原序恰好覆盖194且无重复完成时，称同代两次调用覆盖194。记#109两次启动、仅后次可认定完成。首调用仍为中断；首轮未恢复的真实数据集/正式研究、历史5192、整片单次通过均不升级。

## 冻结输入 SHA256

- 9456c02ef5baa4bb6510f62904bd27dc25142c5a9cc8c616d51ea58625adb313  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard10-new-generation-development-01/terminal-reader-red.stderr`
- 4120228aec4bba2cb7ece6cd3ffa3f1f41ed1f29cb75f1e5a64e72033a8d745f  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard10-new-generation-development-01/outer-wait.json`
- 6407c2cc61fa3685198030deb5d04609885dd6311d1ff6595853554fc517d677  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard10-new-generation-development-01/transport-verified.json`
- 3caeda089adb4de1725e04893776d2534a3d87ca175f1d3d8b192828a58df731  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard10-new-generation-development-01/supervisor.stderr`
- 6192a58500b579847f74f8272566626e34488b082446775cc00a933592195e7b  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard10-new-generation-development-01/evidence/junit.xml`
- 6ad7e60c71cbc1f08ba5df96999635f9b984c85effcdea022e219a34dbdcdff1  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard10-new-generation-development-01/evidence/phases.jsonl`
- 5b4f050481d377edfb7e41b24f93f528af83b694405a461ae36e34188ebe4016  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard10-new-generation-development-01/evidence/worker-wait.json`
- 166ca27ec941ffce94527ed57e0bc099a07cf8cc62cb0932f6a6fa1dfdb0a2a0  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard10-new-generation-development-01/evidence/pytest-command.json`
- 27ef13c726519e6e7e7a22c9f2ae2d6a3f2010c4a9d3a5fa816835b36c46c077  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard10-new-generation-development-01/evidence/collected.json`
- 3caeda089adb4de1725e04893776d2534a3d87ca175f1d3d8b192828a58df731  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard10-new-generation-development-01/evidence/resource-progress.jsonl`
- d2bedacc02cc5b3c49f56c147880128e8e0f194e2c4ac81476ea9149072a8ee2  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard10-new-generation-development-01/evidence/f20-status.json`
- c3a30e0165840e6e483c1d80a256e8cdf126aa4792b48f6e8eede39cf27e896f  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard10-new-generation-development-01/live-case77-supplemental-summary-red.stderr`
- c075e7671a2f2b69d7bdf56efa9e2ef945364073f189192dfea5a8424769b77e  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard10-new-generation-development-01/admission.json`
- 9e3cc2b45c7aa0f5b18ff4d6dafc414766ffe62c170274a21f053dd4b8ad8b3e  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard10-new-generation-development-01/wire.bin`
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard10-new-generation-development-01/terminal-cold-a.json`
- 751105943e6b50fbd63d1070a75797e594f3dee92d1271bdc5bfbeb9aa3849b5  `/tmp/bigsmall-standard10-bounded-driver-01/read_standard10_outcome.py`
- 3cfde46c14f5b669c5e1dff4b628f67f8a63d9fbed752684bb0ef7bff410cb32  `/tmp/bigsmall-standard10-bounded-driver-01/launch_standard10_v2.py`
- 002d54cff28478211673ea604a77989f90519fe5fe8165ab8bc1df28cced3063  `/tmp/bigsmall-standard10-bounded-driver-01/run_standard10_worker.py`
- 6ba40f72d7443e24968c214234316bd5ceb1ed5059251b2faa6d26f84f66e298  `/tmp/bigsmall-standard10-bounded-driver-01/standard10_wire.py`
- b5f6016cf1f3877f7e54c9285e8328dd63918187656fecbcb5a5b145bba5ac30  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-10/selectors.txt`
- d6558a2fb731020d3b244d756c41a8469d4547f15823b5b88b6563fd4682dfcb  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/whole-generation-collection-01/generation-identity.cold-a.json`
- d6558a2fb731020d3b244d756c41a8469d4547f15823b5b88b6563fd4682dfcb  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/whole-generation-collection-01/generation-identity.cold-b.json`
- 15557688c5174a95ac65c54a53175b482163540522f2283c405e17d772120116  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/whole-generation-collection-01/verified.json`
- 42f2c2a71695bf7a5399d3435019cd2805c21d02b417ffe71e2656a663bb8a55  `tests/test_phase12_2_runtime_authenticity.py`
- d1c52e1279e15e8a4902523d7663eb1846e7862ee0c2ff401763344d2ab322fd  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-full-regression-20261203/run_suite.py`
- 15a81d6e848c93177de9a0ee81ab75f859a0565cf6015e76e6d83e3b935ea7b3  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard10-194-execution-after-clean-collection-20261203/plan.json`
