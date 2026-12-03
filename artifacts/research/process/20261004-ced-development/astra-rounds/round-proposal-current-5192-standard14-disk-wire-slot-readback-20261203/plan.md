# Standard-14 已封存四槽 wire 冷读修订

GPT-6.2 Astra · 仅计划

1. 真实终态已存在：内外进程自然0、JUnit单节点通过。首次cold在transport比较已归档名称与当前进程解码名称时报 ValueError，未签收；保留原stderr和空cold-a。producer与receiver共用v1源码，但 RAW 是set，FILES.update逐项插入后 NAMES=tuple(FILES)，业务四个尾槽13–16的含义可随解释器seed改变；逐槽SHA和整包链只保护编号及内容。只读导入同一模块得到：seed0 顺序 scratch-proof/disk-guard/physical-terminal/attempt；seed1 disk-guard/scratch-proof/attempt/physical-terminal；seed2 disk-guard/scratch-proof/physical-terminal/attempt。历史producer种子未知，无需猜种子。旧归档scratch-proof内是actions/raw_states，physical-terminal内是attempt字段。这一轮不运行pytest、模拟、ext4控件或原worker。

2. 仅新增私有冷读观察器和独立新输出目录。在原wire上先用编号读包，保持原magic、stage、wait、Entry单调且唯一、size上限、逐件SHA、总量48MiB、wire52MiB、END链与精确EOF；用源文件固定的前12个槽定义解释已出现的常规件，每件必须逐字匹配旧归档。成功业务须含四个尾槽各一次。核原镜像文件名集合及四份原件的(length,SHA256)多重集等于wire四尾槽，重复计数不可丢失。保留原件文件名/字节与原错误；只在新报告记录 old_label→slot→verified_role。

3. 枚举13–16四角色的全部24个双射，保留每个候选拒绝原因，恰好一个通过。physical-terminal及attempt需分别与冻结的真实 ext4 collected/physical-terminal.json、collected/source/attempt.json（不取fixture/recovery副本或current链接）逐字相同，并按原verify_placement核9 actions、1402观测、1401控制、reset=0、recovery=520、SUCCESS且无安全违规。disk-guard核worker子PID、file_limit、目录dev/inode、起始entries与空间；scratch-proof核before/after同一子目录、唯一真实ext4 /disk-stage mount major/minor。交叉原host outer pid/start_tick及watch序列、实际单叶mount argv、before/after/statvfs和保留22件；各PID按所在namespace角色核对。原三Git、preflight相机、额度正控、48MiB阈值停机控制及完整源码/selector/JUnit/phase全沿用。无解或多解停止；不能按文件名、首个可parse JSON或结果看似成功挑候选。

4. 离线负控只动内存副本：修改内容/编号/长度/链、截断/尾随、错stage、重复或删件；镜像digest多重集不符；交换真实叶或拿fixture副本、错PID、错mount设备或inode；刻意让两角色同时匹配时要求歧义拒绝。保留前12槽稳定及preflight原v1读回正控。两个全新解释器使用不同固定seed，独立只读同一封存件，输出规范映射、四SHA、所有验证和业务结论必须完全相同。禁止改旧wire、镜像、历史源码或已终态receipt，不为成功重复调用业务。

5. 只有唯一映射及原reader全部业务断言通过，才将原192通过+本次单节点通过记为同代193唯一项；旧193整片仍自然exit1。实测仅CPU fixture与磁盘守卫，不涉及真实硬件。以后另立明确版本固定有序tuple和协议标识、跨seed往返控制，不将v2规则用于v1原件。其他独立分片无需等待本轮只读判定。

## 冻结输入 SHA256

- 45ad7202125d07a310360605814284ca7dd4c4bca0969da9439381ea287d64e7  `/tmp/bigsmall-standard10-bounded-driver-01/standard14_retest_wire.py`
- f02ac9e0124851b200fa32fd8e56ba06834b4f3371c305bb1bf9f191028563a9  `/tmp/bigsmall-standard10-bounded-driver-01/read_standard14_retest.py`
- 513db0b9a89fa80cb94bda09d09071c879b3c4b31c7c4090d79413077792a1e2  `/tmp/bigsmall-standard10-bounded-driver-01/run_standard14_retest_worker.py`
- 65e2c103ff77e00c1216b23d4e0a57ff9766a41bfe9745920aaa1767208474d3  `/tmp/bigsmall-standard10-bounded-driver-01/launch_standard14_retest.py`
- 875307bd612f8bcd5ce0c9199c905dc6f67180dbeaec40bc1a7e690a2cbf46ac  `/tmp/bigsmall-standard10-bounded-driver-01/evidence_transfer.py`
- f216282b866e6b734980964c0c436987c312a1410b146e4a68db929fa0da6e86  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-disk-reserve-development-01/standard-14/wire.bin`
- bc44ba3bc5a902cff01f01132c794df1163b046237e487745ebe6e88b772cea2  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-disk-reserve-development-01/standard-14/outer-wait.json`
- 58882ca46a2f10fd2f8d1b77b0284e0fb78b1c46a8c9a04df43797b6e36e428d  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-disk-reserve-development-01/standard-14/transport-verified.json`
- e8bd208653654f23563bcb18141a07331f1159b48b290101ca4d56117b865e36  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-disk-reserve-development-01/standard-14/verified-cold-a.stderr`
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-disk-reserve-development-01/standard-14/verified-cold-a.json`
- be37153479ae7e5680844fa0c18228e2710497fc19da3d2c031b99c81157e815  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-disk-reserve-development-01/standard-14/scratch-before.json`
- 175ad36417f9c5594faf34f2a57c05dd04adb9b1821f2f399a5ac5008a1d0d85  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-disk-reserve-development-01/standard-14/disk-watch.jsonl`
- fc6e808bc1c87a1168a87ea6a9ad2d1b83201248b578ca8878c35785f8523dbe  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-disk-reserve-development-01/standard-14/evidence/attempt.json`
- 4f4db3d396c85874cefe990dee62f2e29bde9d7aedb4fbcd1690017ddb7e5699  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-disk-reserve-development-01/standard-14/evidence/collected.json`
- 8a3a9c8b98ba51c321cb613aacf3f6b7e742e6f0b1ce79e9828087fd9a02a8af  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-disk-reserve-development-01/standard-14/evidence/disk-guard.json`
- 982ec16d392618bdd16dc637afb0e4ae27551ee9443839de4dd6492c46994ec9  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-disk-reserve-development-01/standard-14/evidence/isolation.json`
- e38026960fb8a92851d3a82f2e952c2114a37d6feb600ae3f27ab0313301467b  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-disk-reserve-development-01/standard-14/evidence/junit.xml`
- aad05fca60718435ef221295dce10ce3f4e6243b2d012c9174b2643fad434aa2  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-disk-reserve-development-01/standard-14/evidence/phases.jsonl`
- 40927e58bfd87520afc7b2c86644862fde0c25db6ac93cd091375d03d8b20399  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-disk-reserve-development-01/standard-14/evidence/physical-terminal.json`
- 59d06fcbe94440cabe84545f675d866ce329880936d10e6168d96f4438f09f5d  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-disk-reserve-development-01/standard-14/evidence/pytest-command.json`
- e018ea2ab30194580e7f478b5175b1f0613ee6316419891e9c909756404aac65  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-disk-reserve-development-01/standard-14/evidence/resource-progress.jsonl`
- 906c73eba6298eeab64dad3eee519494d149686f5943e689f06628cc20344af4  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-disk-reserve-development-01/standard-14/evidence/scratch-proof.json`
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-disk-reserve-development-01/standard-14/evidence/stderr`
- bf94b006dcff43bad9715a72660b63d60c709eac2be95d064ea96c8c3a81a760  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-disk-reserve-development-01/standard-14/evidence/stdout`
- 82ebf53237edcfa844c2939b8252c76fffe07b12aa586eff8d8f3248363d8979  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-disk-reserve-development-01/standard-14/evidence/worker-wait.json`
- 290c7fa04b8db07be17ac5c85368f0ad800a12ae884cb57a69292f84760c6cf6  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-disk-reserve-development-01/admission.json`
- 97afa2ada078cd80ec21e64feeee5c140884ba40e96417195a12716e0612080c  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-disk-reserve-development-01/selectors.txt`
- ab5011e0a9487a7859d31e3ee7b40b82c7e9fadd19450232b5e4230fb805c40c  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-disk-reserve-development-01/harness.py`
- ae93bdb5ab13a07e6680c1d9ebae37bff8cf77f81f170728e38a6031193af70a  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-disk-reserve-development-01/git-before.json`
- ae93bdb5ab13a07e6680c1d9ebae37bff8cf77f81f170728e38a6031193af70a  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-disk-reserve-development-01/git-after.json`
- d5aeea99758358ca62dd6a5917408bb2840905a4b669c17f2827c69bb3a45266  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-disk-reserve-development-01/control/outer-wait.json`
- 3bd0854d1c417b6307b920a47c75a0b5636d53a33e1fbe44cc9687068107b6a7  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-disk-reserve-development-01/threshold-control/outer-wait.json`
- 9073a66558515cbeb75f00afa79df6d851427c1acbb17452fb9f32924bad389b  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-disk-reserve-development-01/preflight/wire.bin`
- 906c73eba6298eeab64dad3eee519494d149686f5943e689f06628cc20344af4  `/tmp/bigsmall-disk14-standard-14-oxd5bsk4/pytest/test_actual_path_wires_existin0/collected/physical-terminal.json`
- 40927e58bfd87520afc7b2c86644862fde0c25db6ac93cd091375d03d8b20399  `/tmp/bigsmall-disk14-standard-14-oxd5bsk4/pytest/test_actual_path_wires_existin0/collected/source/attempt.json`
- 4b42f4ae1f28a5887d23a2cd6c3478ef64a8896167f3368f19195353c39bfa60  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard14-real-disk-reserve-20261203/plan.json`
- 997469e9821a037678694ef5b85999ddee5595608e18d533075747b657c66b0d  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-r07-development-01/standard-14/original-failure-cold-a.json`
