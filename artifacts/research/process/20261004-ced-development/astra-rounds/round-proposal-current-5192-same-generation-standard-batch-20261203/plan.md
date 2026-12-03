# 同代通用标准分片批执行计划

GPT-6.2 Astra · 仅计划

1. 以新代 1b8818484b665c5153fb94b5d4c782d6b10b1b288c7a8eddea0fa86e19fcc6d0、产品5b93a70dc615305771e73e5f395c9bd41c74d6f6为唯一来源。既有206项同代已有两次读回；Standard-10首调用的scratch_limit、fixture-order首次预检锁冲突仍保留。冻结32片manifest、5192唯一清单、批内23份selector及原启动/pytest argv与终态。开跑前验证32片按原清单完整分区、批内与既有206及七待办片无交集。旧代结果只校准时限与环境。

2. 新增私有批 runner/worker/reader，仅支持此轮固定23片按表顺序，一个业务子进程。源码中静态映射 label 到只读selector/hash/count、原time/CPU与命名的stage路径；禁止传入命令、节点、任意路径或重排，已终态跳过须校验原始收据不可覆盖。每片单独进程树、namespace、cgroup、私有/tmp、端口、数据库及证据目录。对改序、错摘要、重复、非名单、截断wire、超限、伪造skip和缺失终态做无业务负控，再启动实际批次。

3. 复用 v2 三库 namespace 检查（含submodule），启动/结束逐片可关联相同物理来源、index及clean状态；任何共享输入变化停止受影响片。批首一次真正 inside preflight 由camera自行获取三把原锁，保留独立双wait、EGL、三pass camera/isolation；业务才按原runner持 LOCKS[:2]，非阻塞、核设备/inode与顺序，逐片释放。只读挂载第三锁，保留测试自己管理的资源锁。已知14内部取R07、08涉及G1/专用fixture、两个UTC有独立长运行资源，均不在此批。新发现同inode重入或外部占用留证，不能通过去锁/抢锁继续。

4. 逐片沿原 inside <固定label> /trial-out/<label> <parent-netns>，通用 environment(label,directory)，源根与老插件的受控 PYTHONPATH、loopback-only、空私有vault、软件EGL、core=0、paid=false。01空Git夹具保留仓外/tmp，02的R399子进程继承正确canonical根及PYTHONPATH。无物理硬件、付费或真实外网；G1正式资格不作为离线pytest前置。逐项比较原 pytest-command，唯 @selector 和 --junitxml 的归档目录映射允许变化，保留 -p current_suite_audit、basetemp、原断言及 faulthandler_timeout=180。

5. 每片原standard CPU，实查拓扑与原4,5,6,7,12,13,14,15；业务1800秒、附有界收尾等待。每次新1GiB /tmp、4GiB cgroup、swap=0、pids=512；沿已证 trial-out/witness/shm、流量与私有导出上限。计划现场可用14,167,396,352 B；逐片重算已留证永久占用和本片最大临时与持久化额度，累计≤30GiB、物理reserve≥10GiB并保留256MiB波动，检查inode/RAM。监控scratch、cgroup memory peak/events、pid/tick、实际wall/退出，原大小阈值或超时按实记录。每片保留小型合法raw包，不复制源树或删除历史。参考09曾约601.70秒，绝不按历史时长提前判成挂死。

6. 保留每片唯一入场、selector、generation、原argv、资源与锁回执、stdout/stderr、phase、collection、JUnit、父子实际wait及有界原子传输摘要。采用批专用固定协议标签；F20不在本批，不制作其见证。对使用tests自身资源夹具的节点，保留原断言和workspace/lock审计；非预设可持久化的大输出留在限额内，完整性未证就标缺证，不能将空报告作为通过。两个新进程按片从封存件分别冷读，不复用解析结果。

7. 逐节点以真实collected等于selector、JUnit bigsmall_nodeid唯一、phase及退出核算。pass要求setup/call/teardown均通过；skip必须证明setup或call合法跳过、teardown与JUnit一致且有实际非空原因，xfail/xpass单独辨认。任何failure/error、缺失或冲突均列出，未运行单列。01旧192通过6跳过、26/27/28旧共8跳过仅供核对，不自动认可或抹去新差异。逐片签收真实双wait与双冷读后再合并。资源不足、未知业务失败或归因变化保留原始结果并转新Astra轮；仅在确认隔离且共享前置仍成立时继续无影响的独立下一片。禁止把未知归为通过。 封包头与worker回执及stage绑定同一静态分片编号，错片重放必须拒绝。历史14个环境skip均是setup/teardown通过而call跳过；对这种形态仅去除phase理由开头的固定“Skipped: ”后，与JUnit pytest.skip 的message逐字比对。要求原序逐节点连续phase，JUnit按同序唯一对应。

8. 批内4076个节点。全部合格且每个节点可归属时，加原206最多覆盖4282/5192，跳过仍与通过分列。余910项分属03、04、08、14、25、utc-memory、utc-sqlite，后续依各自原专用环境、锁和时限单独执行；不计本轮，也不改变完整目标。

## 实际执行顺序

| 分片 | 节点 | selector SHA256 |
|---|---:|---|
| standard-01 | 198 | 853a543a0efbc6a6d9227cacc336bcade584715d2836fb9a9d2675419f0202fa |
| standard-02 | 187 | 9426534b8465145d7e03b3c9c836b4fa624499e6c2a8eea2cff248b3be7b2d00 |
| standard-05 | 197 | 37eeb3db15dc4ac007ae2b1488fbbb40ad877b96c108f3bf76bc96af80975179 |
| standard-06 | 196 | a5defdd19b101bb51fc5da2f473c25b78d63128f76cfdbb9093b329960bb46c1 |
| standard-07 | 181 | a4e97d441667090672fa9400f027cb78344132fb98b8330f335c7aaaa1fe94a9 |
| standard-09 | 194 | ebf6ece998627bc77840b8dc5e98f1a18c2e9676c69715d0a621d61d8513fa08 |
| standard-11 | 196 | 948d038e1f37d2993cc01b51e3b044becb669f7b0d5a8b06ae0249bf8fb30033 |
| standard-12 | 194 | 1b90ccadf41cd855827dcf098a1977013637238b7a715bba8ffafd50330ed1cc |
| standard-13 | 161 | 2f3651e811f40e1906cf33815d57a631fcff9fd7add0b3e68d2e04209344d55c |
| standard-15 | 85 | b0df1b1750534b2a3a167fbe728a3e2accdc3065d5df2bd137ead92ceb84c9ba |
| standard-16 | 165 | 73aa849679a6683a36b73402a90effb56b5882c1d6de91fb2f6e0c90cdd5fae5 |
| standard-17 | 190 | 27fb0dd83ee0694d4248dd866539b209a82a8ed907203bafc16412bf61a998c1 |
| standard-18 | 139 | eaea74ef210fe8dc5820856fc39f04cff18f76f1850ee17e3a9503f30043f654 |
| standard-19 | 195 | eff02c31eee24e8d19f98fed3b2884b02052c9c0f2292bd1ee5ff47e5340d945 |
| standard-20 | 147 | 626f7c71e7cd29b47bb5a9e41795ef8b887e4fcc394ab09b9976f70b63717024 |
| standard-21 | 167 | 20b190751a65ca5ee59b5dd720131eab804c445d164988da5e5865bad8c1e7a5 |
| standard-22 | 193 | 9e88ba230cf5ae2c54d7792df957a657797833409c98c22c1df43f327a4e7724 |
| standard-23 | 188 | 2c3879f054f8936337f36f8a741b5f9b1211f571c47b7a95482eea22a3040737 |
| standard-24 | 196 | f6b6f5d02df53f4e28136823b67da22c4402ed532e4d8d3c6d32f94e52c34488 |
| standard-26 | 188 | 79a941487105639ded583f4327f8a9d1ab74c776c191cf354d08b64daf45a377 |
| standard-27 | 200 | 5d65de950b7c4db9da7908d3c69303ba776c2b03827b4307f7b2b5df840d37f5 |
| standard-28 | 182 | 77b7a101450b54573abfe433cd235bec95a9713c371eb054306acb1fbfa68d71 |
| standard-29 | 137 | 70eb7cf0ac3c87268bcc454c695f8282991334e5278209d37c9c0b3714fcec3b |

## 输入 SHA256

- b076afec57667ab7f05beee245dd18c621c19eeb28969b35b4dbb0529d5f8c86  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/fixture-order-development-02/verified-cold-a.json`
- b076afec57667ab7f05beee245dd18c621c19eeb28969b35b4dbb0529d5f8c86  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/fixture-order-development-02/verified-cold-b.json`
- d6558a2fb731020d3b244d756c41a8469d4547f15823b5b88b6563fd4682dfcb  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/whole-generation-collection-01/generation-identity.cold-a.json`
- f244849c46b0215ba49272488b60dc9342e8fcd0fed9b64a66f71a399c276235  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/frozen-collection-reference.json`
- f64a2dfe0708efd722623fccfb2234bfb4c0b0a9b5efa687f56007a85c67a286  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard10-suffix-109-194-development-01/partitioned-cold-a.json`
- db0682200859b004127aadd853e1bb0e511da564f9b955c58b4afc795dd53514  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/manifest.json`
- f7e1645747ff7c80d1900b5b0a3b975ca5f4c515d4b14aea58fc3622535a9f96  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/nodeids.txt`
- d1c52e1279e15e8a4902523d7663eb1846e7862ee0c2ff401763344d2ab322fd  `/tmp/bigsmall-5192-external-tools-qhee69gk/tool-closure/astra-rounds/round-proposal-current-5192-full-regression-20261203/run_suite.py`
- a4f4312db4d3d3bb60cd9342d2c7c6739b9adee36ece70f3d026897e256b3c5e  `/tmp/bigsmall-5192-external-tools-qhee69gk/tool-closure/astra-rounds/round-proposal-current-5191-full-regression-20261202/current_suite_audit.py`
- 93aa7ecf4a6b0a9310381d088756d7e9d41725412bbde2d4c7614a124bb6b4c5  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-full-regression-20261203/plan.json`
- 825430f56c25a4ef1e44de8b9a06f713ea20913f20aa10fb5f3fffa6b03c2b28  `/tmp/bigsmall-standard10-bounded-driver-01/launch_fixture_order_v2.py`
- 874f27e3ef5a50a6ab3f94beca53f74d5018f9cddb2f93fbf3161cc653c85ee6  `/tmp/bigsmall-standard10-bounded-driver-01/run_fixture_order_worker.py`
- a6a056f9230cefa537bebe9e9a2eaae22eaabc08874dadcceaf0898ea2ff17c9  `/tmp/bigsmall-standard10-bounded-driver-01/fixture_order_wire.py`
- dad8b0bb3fa22797efc3d061971642799dc20162b914d357ef6b00a7485178c5  `/tmp/bigsmall-standard10-bounded-driver-01/verify_suffix_git_namespace.py`
- 853a543a0efbc6a6d9227cacc336bcade584715d2836fb9a9d2675419f0202fa  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-01/selectors.txt`
- 575f6b9ea7a62903c410c0a40e1c69b235abfcbd0caee668241c7799cbe8b33e  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-01/start.json`
- 180a4d3aefd67e8ca5b23e3ba4180e0cdd129f316e2ed318fe662c7d1477e67f  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-01/pytest-command.json`
- 674aa84b5bf2e7b9ff8e9d2bc003c7296e9fb76958b8aa57d3d5cea0e7f05cc7  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-01/terminal.json`
- 9426534b8465145d7e03b3c9c836b4fa624499e6c2a8eea2cff248b3be7b2d00  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-02/selectors.txt`
- b737933684c97e37b28f324db35c32aa6b6fe3098517c48ab7d01aaada32a9c8  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-02/start.json`
- 5a3efb71471a2a78165d3ad9f48ee814ba606ac242a48093316e8ecd0030f81c  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-02/pytest-command.json`
- dee22d930ca1693be83d3c88779b1433fa08b5a06b1ac6da6dbe58328b5f852d  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-02/terminal.json`
- 37eeb3db15dc4ac007ae2b1488fbbb40ad877b96c108f3bf76bc96af80975179  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-05/selectors.txt`
- ea315d32d33745120822a766441724e30e80c1f08fbb8342d984f2557c9c0c39  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-05/start.json`
- cc95e6d2399d451b0b0610981db01a38598c85aba5b9dc8bf04f270654307088  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-05/pytest-command.json`
- de7946ac06a5b5af8459f4d66ccd5360da120cde767c2e3ab282e738369c5364  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-05/terminal.json`
- a5defdd19b101bb51fc5da2f473c25b78d63128f76cfdbb9093b329960bb46c1  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-06/selectors.txt`
- bc557a8dbcf0d25dd7b7ac2b82cdd25371e90f9b434bc978595402cc22975b6d  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-06/start.json`
- fd997bede4cae24ca01444d7611c249f5d29b05d7fc0c3b18ef6d2e62bb92ac7  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-06/pytest-command.json`
- bd1fb3ebbe30d91e716ea2b1254e8420cbb5ac63491fbce7a3d5a2b74df81a3b  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-06/terminal.json`
- a4e97d441667090672fa9400f027cb78344132fb98b8330f335c7aaaa1fe94a9  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-07/selectors.txt`
- 2196e31d71854eebdf42310dc9ef413ef69d1809d79b83f5dcfaa7f4ba5229a0  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-07/start.json`
- 978cf3b21cc831a92b7f5148b7259af8e25a09dbf121ca4427101f1722871ee3  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-07/pytest-command.json`
- 09396aba29cf2d34d893a40dfa8576cd680d37b003bc67332d004a1892113aec  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-07/terminal.json`
- ebf6ece998627bc77840b8dc5e98f1a18c2e9676c69715d0a621d61d8513fa08  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-09/selectors.txt`
- fa1ac541d6cc0b0a1c3a2f9c6482975b8eae54822c8a41b3c4e3d555bbd6611f  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-09/start.json`
- f58f5ceb494e2b987466f56865e668fab2375664d2a7b7adc87dcf0b663fd55e  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-09/pytest-command.json`
- c09e0a2ab3dc947081931f5cdc6225d21284df9e62b57cf70fac71b469aa27d7  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-09/terminal.json`
- 948d038e1f37d2993cc01b51e3b044becb669f7b0d5a8b06ae0249bf8fb30033  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-11/selectors.txt`
- 6ba27098681b6e30d0456279f96fdfe553238025762391f97bec0bbd2022e97b  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-11/start.json`
- 85bb69231ab38577f27795e7eb0444e2faad00c1149f22caa7f78a67ac066e66  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-11/pytest-command.json`
- 44fef7bc11fd9c1566d995b6fa730b429ba91c1408258d31567f481134806d67  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-11/terminal.json`
- 1b90ccadf41cd855827dcf098a1977013637238b7a715bba8ffafd50330ed1cc  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-12/selectors.txt`
- 10c711940a97ee863344284836be4bce1a649364fb6bdc5e34e8449f1996a524  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-12/start.json`
- 84bcb86981b229eccd2b4791a3b285462ad5c3fbfc659ebb64d1f5f4bcfeabc6  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-12/pytest-command.json`
- be1cc646adc3a775417c731ee2ef7b1db4848b40157c31273fbb25ae02715c29  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-12/terminal.json`
- 2f3651e811f40e1906cf33815d57a631fcff9fd7add0b3e68d2e04209344d55c  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-13/selectors.txt`
- 645cc6a4c05b68634720133a98dca9709c99582be78878c372770948b8dbb97f  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-13/start.json`
- fddaee5b11588640eecacf6d32bbafad5a5bd0babc1779d60f7f63268fd0915d  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-13/pytest-command.json`
- 09740742ecd757e3750c9bc8c7eab230e08f30a02a5920de0d3a7347f64e5a80  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-13/terminal.json`
- b0df1b1750534b2a3a167fbe728a3e2accdc3065d5df2bd137ead92ceb84c9ba  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-15/selectors.txt`
- 024f46f516d374c3cd0f1a40d714750e13491131e6b9bbd50ad9935cb3588007  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-15/start.json`
- 7ecd8831a684a3cc167d72bbbabeef461f6841b7fb63b0411f5ad066d638bd9b  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-15/pytest-command.json`
- 3db395d909d240287407d8965225429f0df58f57815f1850effbd9b13bff3f21  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-15/terminal.json`
- 73aa849679a6683a36b73402a90effb56b5882c1d6de91fb2f6e0c90cdd5fae5  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-16/selectors.txt`
- 414410a7de75bbce092420531624a03465c66e4d55f42ecb5ff7dd70cd112414  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-16/start.json`
- 430dc3e8185fa807c23a615b65dc8406c968d2b8ce02428474d454e94958c26a  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-16/pytest-command.json`
- c31bc33775603872a4e66ed4d8f5c7b39c4101688ab4c4e3d045842baa389066  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-16/terminal.json`
- 27fb0dd83ee0694d4248dd866539b209a82a8ed907203bafc16412bf61a998c1  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-17/selectors.txt`
- 07faf64bdbf8549a70b6cb6216056d78ad028be9f5e68a2917a110c36ebd6310  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-17/start.json`
- 90183e530814adeed9158d4155c4d93da72f34ef1be892e93fe680f532107fe7  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-17/pytest-command.json`
- 25b8164a71f1d69a4f65235ded59c79d0bfb9fdce40920146f794e7ad284ff46  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-17/terminal.json`
- eaea74ef210fe8dc5820856fc39f04cff18f76f1850ee17e3a9503f30043f654  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-18/selectors.txt`
- e27d28f6a90cd23a79852c1a6f48ffaf428e1e716c347a01e76331132665c2f2  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-18/start.json`
- 17689bd3e9d0327d509ae8e7146832d4ba93070cc7c410ff101ba6d5b7e0e090  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-18/pytest-command.json`
- 66a1329122b3f50e9e41fb4383a6f21a324f4e7847ab7eb5b27ae7cbc743ef5f  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-18/terminal.json`
- eff02c31eee24e8d19f98fed3b2884b02052c9c0f2292bd1ee5ff47e5340d945  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-19/selectors.txt`
- 5128e316f42a8e682713178dd2826ba677782534fa50a61b71bf630cedddf04a  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-19/start.json`
- 9794bf2b5edc30f1a027ce21784eaf4998939cb15ef59a29a1a913ef77cc2b28  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-19/pytest-command.json`
- 66add3e140e995c71a6aff09374c1f26d489f7878933474297047e28ea8dbf73  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-19/terminal.json`
- 626f7c71e7cd29b47bb5a9e41795ef8b887e4fcc394ab09b9976f70b63717024  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-20/selectors.txt`
- 972d9c62940742f2054a08aa496504e91dafd09bee5f56917dcced6fcf471f97  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-20/start.json`
- 9c2dd3b4b44cca940c90e57722f439457d4b6244fbfa37088c837c79eadc7bea  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-20/pytest-command.json`
- 2019e958302d7edd668474778bb97ba51b6a9cb3371e1eac08a0caeff778ddfa  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-20/terminal.json`
- 20b190751a65ca5ee59b5dd720131eab804c445d164988da5e5865bad8c1e7a5  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-21/selectors.txt`
- 6e5c7dd7ba4b2663d9ca14c39a76c00c23cad4473792b61a3966afabd2db9b8f  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-21/start.json`
- 3f747cb8186ba92a550753bcbc8cf3bbbdb4d938a37510ffdd09d9e371444a21  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-21/pytest-command.json`
- 350bfda674d4d7d6842fd7467002521e3f2f2703e8f4901104a7231f0626d1b8  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-21/terminal.json`
- 9e88ba230cf5ae2c54d7792df957a657797833409c98c22c1df43f327a4e7724  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-22/selectors.txt`
- c8cf4fdc2ed08707bc1d8515371e42526db5a4bf19f13a000031b2edec0f1563  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-22/start.json`
- cd0ba2cdb43e08f9114f0b58618bd77aa30462b9afd42e98088a1b9aa0c86049  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-22/pytest-command.json`
- ffa3faf981b723c7a484b07e44c2bbd38e96e59b3233e27d7a8c049ce25c7d80  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-22/terminal.json`
- 2c3879f054f8936337f36f8a741b5f9b1211f571c47b7a95482eea22a3040737  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-23/selectors.txt`
- e551a5bd33d2a2a1e9d957e93fd5c284ce38964969bce331cf611a553b576f3a  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-23/start.json`
- ba08399ada081a41028c597e18e6f2df2b43af7a34e500ec6e52dae2b0394c64  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-23/pytest-command.json`
- e9245332da24dc1f110dbfb2a9e0039bad1a4c69f304fad64c230fa0a73e842b  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-23/terminal.json`
- f6b6f5d02df53f4e28136823b67da22c4402ed532e4d8d3c6d32f94e52c34488  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-24/selectors.txt`
- ac5c0329ac3b48e3ff36d3877612a014e5d758228b55083c2211c75bccb4cc32  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-24/start.json`
- 28f0e569c3e616cb59147983560bb31c13e8eeb39936627ed1a5ca4cee76dda1  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-24/pytest-command.json`
- 3f5c8e4842ca0b1892212317c9bfce40251071668ed71bc74e98a5d7587a8c10  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-24/terminal.json`
- 79a941487105639ded583f4327f8a9d1ab74c776c191cf354d08b64daf45a377  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-26/selectors.txt`
- 99a75476502faaf58969c7872e8555c832a0db11d54d6ba78dca446739e08e07  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-26/start.json`
- 2fa86e682d72bd3bb4b2834b31fa39e761ae726558d800f6c909aa6e5c488005  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-26/pytest-command.json`
- b8e16ddc9a06fa67af37663039020f0ff91ddf1211aae579077b439257f83261  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-26/terminal.json`
- 5d65de950b7c4db9da7908d3c69303ba776c2b03827b4307f7b2b5df840d37f5  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-27/selectors.txt`
- 800d619953991d0c93908684b2715148f66396e8c9a81c053aec1f3eae7f2ed1  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-27/start.json`
- dddb0ea1bacd799bd0e49b51cd1852e316be7aafd2ec84cfa7388ca60914c06b  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-27/pytest-command.json`
- d00ee21ee99b191ecedb0dc375540800fcc3e4277f0a73f885b4519b616ce80a  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-27/terminal.json`
- 77b7a101450b54573abfe433cd235bec95a9713c371eb054306acb1fbfa68d71  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-28/selectors.txt`
- 6c32b077ebc7f6690c7d7ddb054970eded9f5a71f12021b145ff8a1233b805cb  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-28/start.json`
- 470983f970428b33f78a07b26c0eadcde3b3e472ef7cc78d3ea9fd61571b4f04  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-28/pytest-command.json`
- 5dd8c75ef3137272ebda601a76051f4256920a374a6ddc849859fb7aff454381  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-28/terminal.json`
- 70eb7cf0ac3c87268bcc454c695f8282991334e5278209d37c9c0b3714fcec3b  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-29/selectors.txt`
- f01fc575d0b9802daf5b4bdf38208c63719c13e67834d387d0864ba20700fd30  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-29/start.json`
- 39b2de1e30cdc976af42b014d1462c43e92d5f8d76b22de97c80390c58224671  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-29/pytest-command.json`
- 53c1ae729e3378da83b35972021d53e0bca2e49d146afa866f7b089282dc9719  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-29/terminal.json`
