# G3 独立评分器归档根路径修正

GPT-6.2 Astra · b4403939e0cf71e2a3abc99f24436734d59eea81

## 原始失败与定位

prepare 在 CLI 入口调用 Path(...).resolve()，score 仅 map(Path, ...)；score 第127行把相对 out/fixture-archive 传给 load_protocol_opportunities，后者因真实校验失败抛 ValueError。首次退出1，独立 gate 的 a/b 各方法记录字节一致。上游独立诊断报告同字节相对路径 INVALID（resolved child 无法 relative_to 相对 archive），绝对路径 INCOMPLETE、integrity_valid=true、opportunity_count=1、errors=[]。这是单机会软件夹具的预期范围。

## 唯一修改

在 check_legacy_inputs.py 的 score 函数首行加 out = out.resolve()，只对 archive/case 的入口路径规范化一次，早于读取 blind.json；保留 b3、joint、result 的现有参数和写入规则。复核一行 diff；不改 protocol_evidence、_inside、路径限制、角色、证据内容、门记录、正式许可或统计。

## 受控读回

复核 SHA、原 stdout/stderr/exit 与已封存的两对门记录；父轮113项原测试与两次 CLI 结果沿用。新空输出目录中，以同一解释器 -I -B 从 repo 根分别启动两次独立冷读：score 相对 case、a-B3/gate-records.json、a-JOINT/gate-records.json、全新 relative-score.json；第二次 score 绝对 case 的相同已核字节、b-B3 和 b-JOINT 的 gate-records.json、另一个全新 absolute-score.json。保存 argv/cwd/exit/stdout/stderr、两个评分文件及摘要。无需重建 fixture、重新执行 gate 或运行原生实验。

## 验收与止步

两次 exit 0，评分文件逐字相同，两方法原始 SHA 对应，independent_label_join 各保留一个 eligible_valid，反标签对照和 label_changes_leave_gate_results_bound 成立；原 archive 验证仍 INCOMPLETE 且 integrity_valid，MOCK、formal_source_accepted=false。对照修复前后冻结原件全数重算 SHA，原 failure exit 1 保留。新异常停止并保存新前缀原件，不宽免校验。

## SHA256

- f563ef9468b31d2918cb8bb12a9e04c92986ab51f8d562d2c5cdab3833e23d8d  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-gate-source-integration-20261202/plan.json
- 5f3976db967f58ab9a8513785e7c2d18c429158e1034eb38bd607306f271f09b  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-gate-source-integration-20261202/check_legacy_inputs.py
- aba69e8815a9e4873b6cd5b1a8fffe1cdc8c3a5004b9f498559ea6a5cada9154  src/cloud_edge_robot_arm/research/protocol_evidence.py
- 02628e1ede876c6b04fc2940111436b35113eb9d19dffb7312af494713d87964  scripts/run_rgbd_gate_replay.py
- 4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/initial-score.exit
- 6b9b15dec34f2a5d5d6cd7583894e6714eb0ce54bafd0d89bc185eae2df0f5b3  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/initial-score.stderr
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/initial-score.stdout
- c6bc95d839aaa28b4ae6ca956a35eb6cc92546b5ca7adaf6503f88e769741be7  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/a-B3/gate-records.json
- f820251cfae4f47ec2b1e090922b46c6fa648fd02c862eb587fafd2c9e42e6ed  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/a-JOINT/gate-records.json
- c6bc95d839aaa28b4ae6ca956a35eb6cc92546b5ca7adaf6503f88e769741be7  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/b-B3/gate-records.json
- f820251cfae4f47ec2b1e090922b46c6fa648fd02c862eb587fafd2c9e42e6ed  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/b-JOINT/gate-records.json
- 1584d95d0ce075762d862309963b2d0e0458de4ab30d9f7928570c0dbcc4b732  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/a-B3/report.json
- c63d7fa82435fcaeff9f0c3b3874317630e8668956baa19f3f59c4a7b4f2d922  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/a-JOINT/report.json
- 1584d95d0ce075762d862309963b2d0e0458de4ab30d9f7928570c0dbcc4b732  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/b-B3/report.json
- c63d7fa82435fcaeff9f0c3b3874317630e8668956baa19f3f59c4a7b4f2d922  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/b-JOINT/report.json
- 34110b18a844a9c48043c3cd0e4eb11afaa4c329a8b154f6c0135b6ac092fbd1  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-archive/evidence-pools.json
- a6e3be8fea7a46ecd91792f30e9f7d03dafc4dac514e0634b89474589a9a4959  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-archive/evidence-rules.json
- f0b5b775f81995a801cc067196d156b235a626e619003e26cf0d0fece3c0f56c  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-archive/excluded-groups.json
- 0873a39c43255d7b959ed6599710113e1b43b1ac5a7eb074ad256f1226df91c2  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-archive/generation-attempts.json
- b5948f7f699bf2048f97b4d3cdbf2c9cfc0f2b8edc538e7004e6a9de6414692c  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-archive/history/000000.json
- 37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-archive/missing-opportunities.json
- 73312ee15ceb8e8580f02633ac408d97c5b9dcbb822f2ffc76452f9bdc15d041  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-archive/opportunities.json
- c942ea521a7a472c816efa2587e1fdc04836f887da7cf9d0753b1f3fcedc2b81  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-archive/pool-lock.json
- e1f01f727eea5d70719761c26809d0f2b4ecde7e0409230d56ff0546b41e97f7  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-archive/protocol-evidence.json
- 28997e08fa85f700a0b9b3eb9152a0374204cc3011dd839231f4b4bafb88c55b  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-archive/raw/formal-0001/opportunity/actuator-provenance.json
- d7488e33d6551bfd0c4851bb874c95bcf57b23a07b68a73f599dd93a57b44148  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-archive/raw/formal-0001/opportunity/candidate-actions.json
- f73961d3048a856982fdc57ca9be9cc9ecb58e43f08cda47c3eb28ab354428be  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-archive/raw/formal-0001/opportunity/capture.json
- 7a7bb4360aa5768fa6998499f4dba4fff8eeaa7de20a5f4019ce23f9d66484b7  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-archive/raw/formal-0001/opportunity/commands.json
- d74083b8ddb4e05d765e6b0bec5b26e62d89a823a8e251dcc9ca7b3854eca4bb  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-archive/raw/formal-0001/opportunity/context.json
- 1661d673f5fe47340768bbea26a6682040fc66e0c69f16f33d0591454546849b  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-archive/raw/formal-0001/opportunity/depth.npy
- f0bf2dc75af6993b093c47982237ba9b498319ba5813ebc6667493ac57347491  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-archive/raw/formal-0001/opportunity/instances.npy
- 304bdaf69ff37a99549d2416fdcefc28b861be02934b25066a07390978cd715a  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-archive/raw/formal-0001/opportunity/observation.json
- 9d45f7c51835909f35f535f643dafbb8d9a28a05ded3c39e333953b3e787d947  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-archive/raw/formal-0001/opportunity/physical-observations.json
- 07a526fcdd7b2f0e4b78914605089f7e1a31a273511b161c3126084410290a50  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-archive/raw/formal-0001/opportunity/rgb.png
- 37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-archive/recovery-faults.json
- 33d3c5c84b0481c6edf970dbbb3b7b2373964ee19dd10976afa3a8f0f3f22784  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-archive/source-registry.json
- a03771cc9e6227a9600ba1da98bee4d88600a41678a931bb8ae44b203925a77a  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-source/history/used.json
- 28997e08fa85f700a0b9b3eb9152a0374204cc3011dd839231f4b4bafb88c55b  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-source/opportunity/actuator-provenance.json
- d7488e33d6551bfd0c4851bb874c95bcf57b23a07b68a73f599dd93a57b44148  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-source/opportunity/candidate-actions.json
- f73961d3048a856982fdc57ca9be9cc9ecb58e43f08cda47c3eb28ab354428be  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-source/opportunity/capture.json
- 7a7bb4360aa5768fa6998499f4dba4fff8eeaa7de20a5f4019ce23f9d66484b7  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-source/opportunity/commands.json
- d74083b8ddb4e05d765e6b0bec5b26e62d89a823a8e251dcc9ca7b3854eca4bb  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-source/opportunity/context.json
- 1661d673f5fe47340768bbea26a6682040fc66e0c69f16f33d0591454546849b  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-source/opportunity/depth.npy
- f0bf2dc75af6993b093c47982237ba9b498319ba5813ebc6667493ac57347491  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-source/opportunity/instances.npy
- 304bdaf69ff37a99549d2416fdcefc28b861be02934b25066a07390978cd715a  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-source/opportunity/observation.json
- 9d45f7c51835909f35f535f643dafbb8d9a28a05ded3c39e333953b3e787d947  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-source/opportunity/physical-observations.json
- 07a526fcdd7b2f0e4b78914605089f7e1a31a273511b161c3126084410290a50  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-source/opportunity/rgb.png
- 83b664f54cff55b3d29336916316b059ada325a028dd6046c38828100b72819d  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-source/opportunity-support/recovery/actuator-provenance.json
- 1edf66bc91fcd2f4c12e4aad36a5a3cbf621bc9e2641a5a0be00defd9a8fba79  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-source/opportunity-support/recovery/attempt.json
- 401b03529e15fe82c7a30277e9fa703d537a3ee97155800bc23b7f3490ee7ba5  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-source/opportunity-support/recovery/commands.json
- 34f211eae36af90acd328dbc0a1df2efbc816ed7295dede3b60146a041f8e0d9  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-source/opportunity-support/recovery/fault-events.json
- 91217ba7ee3ba214903bbda668f581b503846f85f9783d786e5e6a25ea5e992f  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-source/opportunity-support/recovery/physical-observations.json
- be7fe588f2c03092325632a2d04bf91686b04d8d59843c64b9dcc3010fdda758  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-source/opportunity-support/recovery/teacher-actions.json
- 67e693502ae8d960e444c23cd18d283ffc5ac348eef727852025063725ff807b  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/method-input/blind.json
- bbeeadd154ad2677656ff4bda5efc3890d89e967c3240ba0856ffc5cd86443fb  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/scorer/legacy-witness.json
