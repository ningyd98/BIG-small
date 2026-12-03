# Standard-08 空间中断后同代恢复

GPT-6.2 Astra · 仅计划

1. 首调用 worker_exit=2、scratch_limit、1429.776189629s，outer_exit=0，双流完整，wire 8,033,562 B，SHA 13bc7fe8f353aa52c829379c13f69c83447a0b4ef4f1f1e8f859a8ddd95f3877，Git前后相同、无OOM。按原190顺序，#1–173均有唯一JUnit身份和三阶段通过；#174 memory setup/teardown通过、call失败，JUnit明载OSError [Errno 28] No space left on device。#175 sqlite仅setup通过，末JUnit只有time=0.000且无身份/子项，不能认定通过。#176–190未启动。保留资源失败、开始未完成和15未运行三个不同类别。

2. 先由两个独立冷读进程按冻结wire重算wait、Git、selector、JUnit/phase映射；仅此冻结残项允许作为未映射诊断，错序、重复或其他缺失必须拒绝。45个raw均已核index摘要、长度、实际nodeid：38个R175逐一对应#131–168，7个R158逐一对应#169–175。仅前173的38+5件在schema、命令/PID、清理、observer恢复、UUID等语义独立通过后计前缀验收。#174/175各一件只计失败或中断现场，#176–182七件未产生。引入错绑定、跨调用、缺侧件和假匿名成功负控。原完整签收reader保留失败，分段读回不赋予原片自然成功。

3. 用冻结原字节切成#174、#175、#176–190三段；节点和末换行SHA在本JSON中。不重跑成功173项。先复核原fixture的作用域、tmp_path、monkeypatch、T2观察器还原、模块/会话共享资源及任何顺序依赖；若不能证明独立则暂停该段。新私有launcher仅认三组固定节点/摘要，独立输出目录。沿同代1b8818484b665c5153fb94b5d4c782d6b10b1b288c7a8eddea0fa86e19fcc6d0、冻结08配方 timeout=0/7200秒、原8 CPU、三Git、原两锁、软件EGL/离线禁付费、4GiB cgroup零swap及原golden。三段预期R158分别1、1、7件，R175均0；从各段自己的原件、阶段和双层wait双冷读。

4. 旧pytest留存3,432,169,472 B；两个memory/sqlite目录934,891,520及900,435,968 B，并非峰值。优先各在干净的独立1280MiB /tmp中各试一次，末15项用1024MiB并先按实际旧目录核该段累计。原基线30,122,614,784 B、原全额1,346,371,584 B；改1280MiB新增256MiB，再留256MiB波动后距30GiB仍有 206397440 B，仅为旧时刻的算例。逐次重算所有持久根/临时最大增量和10GiB物理保底；校验真实tmpfs容量、inodes、RSS/cgroup及停止守卫。若受预算限制，只有重新核算表明1024MiB单段有合理空间时可在启动前锁定该值；不能保障则暂停。记录阶段、最小free与峰值，禁止清除旧产物、动态扩大或重复试容量。新的失败保持原样另立轮。

5. 原UTC未启动、队列释锁。先排除旧supervisor或新UTC/14任务接手，同一业务互斥lease空闲再启动；memory、sqlite串行，各一个原节点、5400s、原CPU分别2/3/10/11与0/1/8/9、1GiB scratch、4GiB零swap、无faulthandler覆盖、不加外层渲染锁。使用同一冻结golden和原R158/R175环境，真实读回单节点侧件/资源与双终态。二者无需等待08修复成功，但不得与08或14争用。多次调用累计190只在173前缀和后三段签收均完整时成立，原exit2仍独立保留。

## 冻结切片

- #174–#174  35eeb5f7d6088ee67c1e7d77c1bd79436c1c32864cb45065906500bf9bee6dc5
- #175–#175  a61bf62124020d2f7a9ba51e5c724226f2f8a5a0d00c25fb04a2964bfc72cc5f
- #176–#190  c7e243c33972e8036a470f2d8a41058b48266800319a2aa43fef54b45fccd381

## 输入 SHA256

- bba07112c4491db78da544da45e52e78d829ad48fe95e78949d66ed81a00966a  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/admission.json`
- 13bc7fe8f353aa52c829379c13f69c83447a0b4ef4f1f1e8f859a8ddd95f3877  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/wire.bin`
- de3e38497c52204efbda7c33991f302a344fe8c485956a271d414e54f65609f6  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/transport-verified.json`
- 860ae494e3ff5c798a63aec853f3c6e586200e5f7a41dd14bd3706800e560d1c  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/outer-wait.json`
- ae93bdb5ab13a07e6680c1d9ebae37bff8cf77f81f170728e38a6031193af70a  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/git-after.json`
- ae93bdb5ab13a07e6680c1d9ebae37bff8cf77f81f170728e38a6031193af70a  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/git-before.json`
- c1d70b51bfd07fd4a259b5e7eca73ea0fb15fb4ed187169f2626d56b9ff50416  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/verified-cold-a.stderr`
- 6916ab7cfd8be81e0bd83708396fbf561cb858c34fb6b13acaf42f751c14d486  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-01.raw`
- 27aa4e8881d653e7b5c46f685e6ecaaa9af40d84608df30be616470370c19b4f  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-19.raw`
- 19a6aeda636f1a2b8d87a74537ad1fb2acda72ce5fdf4ee94a4e485347dc8b77  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-32.raw`
- 836555a458a31ef4efacddc462b712f93bfd231fbb0e767c42b4459ebd71b43a  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-05.raw`
- c043248457b097885b55eef3c630580e44d91ad96efea6c9e5652ba8beaa3a38  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/phases.jsonl`
- cd8532ea80959f00598a2af88302f4542c04be51312276772636c9887b9d78ee  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-13.raw`
- bd8e93c039c3d3777921190571c09b6d6bd4192d034469cb5828c9a778a5f83d  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-35.raw`
- 6784418b3d1ce2ab042bead0b3fc898e716a513873f6c0b0d885c6f73dc18726  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-33.raw`
- 9d33f6fbe4b6a03e3cbdb6a94d6b3f46d053ea673dfdca117de991bc6946e502  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-17.raw`
- b72ca48618a6661ba13406b8101811408e92cc8af8c346fe91aefac0ffc3fbb3  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-36.raw`
- 4dca1cd96b32df7843510c859836f8eddbb4358b5bcd231c3c3f1660eb1d161b  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/junit.xml`
- 4286ea7cd777e3b0206bdc8d0e6c751c5484f0323043d6398cdeb110bbcff95b  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-07.raw`
- c23c563191c61724b8f94b90301eeb27eca66b6a4e24ff60920c42d58f400907  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-24.raw`
- ec76763276a24d8b032588d8455f4e1cadea4b7ac058541453ab9e607a6c9968  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-23.raw`
- a4f4ed04db662e80c8d9508464f3cd9349ba0515a69c96837a9430f151609a2a  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-06.raw`
- 0a9d60f688d3661e264546f4c6e7810bdab06a8290c6e79ae8735190286ce1a6  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-21.raw`
- 984940d09dd0e52e68a79cedd7d72edef50058aa38432c95873feab005e40eae  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-22.raw`
- 7befbd4edad587dc97803d272bdf5e026ee78cff732a38f186ee1c7d7d655f3d  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/stdout`
- 90267fc7e4cfecc43a742e464f1e55f620b42d99e2eeced6b9fde9ecdc834dea  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-37.raw`
- 24b1cad246af1374236f56de3bd2381a2c93b6ccf139221507470aff1d6f4df4  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-15.raw`
- 2768b417c83b2fc9574e8de8d683f432308370a3e0ac18d50005ecb1e1858113  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-03.raw`
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/stderr`
- 12d9ae1e4a73fd4ef2af6966afb870f005ca6f6e90f48ce4113177edbf862af1  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-34.raw`
- a3fb6ec6fffb9966422bef142e6145d443aef522053a9593a3f2b7e73900f2cb  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-11.raw`
- 5ea584e88aa6e76e3af069fa04d0f73cfd5db101f8b5f6582ed978123b30cd69  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-20.raw`
- f7129dff18b1a90ec0931ac0a3226866e36c8e86e2c3b0a889f33c041afe3a92  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-12.raw`
- 79043edd8b8e5803d98b414facdd8f758d2a8258302a04811e70b1212e9c47c3  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-10.raw`
- 02ae3e29aeb3d6acf04b0321400d88f51eb96965df87c3e4ec247e3f855e1d03  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-39.raw`
- 85c02e7b30fc1dee81bfc21a64c1ecc213faf6147e0908d1c84155f2719e5284  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-28.raw`
- e865f1df223bbaa6d190dd6fafdd8e735c20a6a44d8badc45652723fd03a62f6  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/worker-wait.json`
- ed053256964ff43ec452048ee8113497029bb1f07d4eb6b935cfa90511280cff  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-38.raw`
- 7ac2a3f33b3e127e3117e32a117bc6ee4897b827239994ef6b306d4079baf12d  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/collected.json`
- 4bd96a190dcb64c5eadff1959bcfb279146d549db6b993afae832c80899579b7  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-41.raw`
- b93f3254c431942496658c027def75171bb54c24a6e7f1238a71a8e717364b7c  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-index.json`
- 704d7bd32f0fa410c875868729ba16cec925a422013c9151f2bf81bcb9d34f5d  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-26.raw`
- 9a6bba30a85cd6cac3dbcc46f72ab28a6d0823306bf22d5679e831c942a3525a  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-27.raw`
- ababa39c2caa1b542d3ba0b6e1fb7e256f599b281f4dc63ff8f6acb925d27851  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-09.raw`
- 0a61057a8be00f2ed2aead8e0f31f972410f8c7c99ddcc58c8284f726db4845b  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/pytest-command.json`
- 54fd2428cd8181981ef7ea35b8ced61fbae33a6571a10de4868eea52eb32e2f8  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-30.raw`
- 1a659f595713de673007d695d0479da052928fa422341bb2445a3014be1483b8  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-31.raw`
- 2eaf82b87dff4072bfdd10bef68483e98a1d3ee59994341c925ce1d7edbd49d9  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/resource-progress.jsonl`
- 607dc786cbc265cd355462601e4a931616bc9bfb88c4b31e0d75cf2dc1bfa011  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-08.raw`
- dc2ddc080e45c5a40465c9c99a1a30ccbde76d4a961c66869ec36a346e0445ad  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-25.raw`
- 57fc41c47e1c334373fa160b48517f69e9bbff88f96346d162e3ffee9d43005c  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-45.raw`
- d92f63d25d395cd20448619c317aa3b46f0e3be1763a64f129b6fd461c804648  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-43.raw`
- cf8de034eb0a221fedd8569cb4d3f209ed6d29f4557c96c51fe46e10149d86ef  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-44.raw`
- 982ec16d392618bdd16dc637afb0e4ae27551ee9443839de4dd6492c46994ec9  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/isolation.json`
- ba4b0a02e05babe082ef910e12291b8bf38bc963e36a8fbfa99ef766b6853369  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-04.raw`
- 54743c6d14dda0b3ff0b42e62ef11b9d81908248d692ae8a2207b7756ad6795f  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-02.raw`
- c148531b6e4c114858d53c0f70b9d97c9077ec1d9ea37455eaa42d224579603f  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-16.raw`
- 2aad87f682dd0ad9fadd8b312646fd85c359b620334c5328f14e2c15dd117deb  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-42.raw`
- 58159d901e7f1ab65e7cd49a09c109a2897f3069334cb8fa778aef0e8853ec38  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-14.raw`
- 2a65640d83ef4f6fa725a7220820120c4920598e06b124ffa30dc85a0719b679  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-40.raw`
- f6bed9696a031759f389335b00bd81af232cec7166f76e7770cc2c40e4fbb681  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-18.raw`
- df3f1807533c8452d32080622b09df8e685c6dde6bfa988de24e515addfd4f07  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-long-development-01/standard-08/evidence/long-29.raw`
- 91380d1ac1322fdd4b7f4d26c87283057e8b1b0adb9d5aa05b6df172646980a0  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard08-exit139-02/standard-08/selectors.txt`
- b8283474f9ed34fde409e2e8a06256227b76e569505a892c6b661bd5dd9d3857  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard08-scratch-census-20261203/plan.json`
- 2284d96a65e66f4a453601154428c647e108ed0ce9e14d4344ee1591cae0fe87  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-same-generation-r158-long-shards-20261203/plan.json`
- 4faa09f6701241acd2316571595ff023a636653ccd3356f3133276efc4806440  `tests/test_operational_runtime_closure.py`
- dc504fcbb226faa67d91f5c4263db83bdec7640c271ec0a35aa8dd812bb50611  `/tmp/bigsmall-standard10-bounded-driver-01/launch_standard_long.py`
- 8c2dbdb521fdad4150c50b97cd310af27d966e84edd14272deae9c6ebb768260  `/tmp/bigsmall-standard10-bounded-driver-01/run_standard_long_worker.py`
- 974863fdd6c33ff0eb74628658469fe6c96ebf2dc3531fb4d9550cef6b7cbd5a  `/tmp/bigsmall-standard10-bounded-driver-01/read_standard_long.py`
- b02efd8320cc6299c17883e9d64c1e1454ee435eb2d9190eda5265c55bc2a408  `/tmp/bigsmall-standard10-bounded-driver-01/standard_long_artifacts.py`
- 483b4ef5adc4a60cf528b8e3e1fa943f0234a0d240dbb785545c60aaa142aa60  `/tmp/bigsmall-standard10-bounded-driver-01/standard_long_config.py`
- ca5d084cbe3f4b827aea04b1e6a5fe3078b15f89381ef96d0d715c7edbb321ae  `/tmp/bigsmall-standard10-bounded-driver-01/standard_long_wire.py`
