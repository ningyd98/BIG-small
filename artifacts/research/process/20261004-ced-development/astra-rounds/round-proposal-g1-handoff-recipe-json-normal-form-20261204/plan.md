# G1 配方的 JSON 值比较

## 实测边界

禁用渲染后原模块已导入，真实 batch_request 已生成，归档字节对照已通过。02 首次及形态诊断均 exit 1。现场记录显示两种编码字节不同、生产摘要匹配紧凑原始字节、两种 JSON 解码后相等；actions[0] 与 actions[1] 的 horizon、tail_basis 下各一个 registered_dt_ratio 在内存为 tuple，解码后为 list。失败发生在诊断条件，将 JSON 解码值与 Python 对象直接比较；该次未完成后续生产门读回。

## 唯一改动

保留 v2 与 02 全部原件。在全新私有 v3 sibling 中只将 json.loads(compact_bytes) == recipe 替换为 json.loads(compact_bytes) == json.loads(recipe_raw)。执行前记录 v3 SHA，并对比完整 diff 仅此表达式。请求和配方 encode 结果仍逐槽与冻结文件逐字相等；recipe_file_sha256 直接按带缩进和末尾 LF 的原字节计算，recipe_canonical_sha256 直接以 production.digest(recipe) 对照 SHA256(compact_bytes)，继续要求两编码字节不同。保留现有换字节、改值负控及每槽承诺；不得用重序列化替换任一原始字节流或修改四处业务值。

## 实施与签收

复核父计划全部 pins；沿原 bwrap --clearenv、MUJOCO_GL=disable、相同只读源/解释器/三个冻结导入路径、无网络无设备、禁止写与原审计。新私有目录 g1-independent-release-handoff-20261204-03，独立进程重复同根读回，另以真实另一根做绝对账本对照。两次规范输出与逐槽双摘要必须一致；验证无独立授权或错摘要拒绝、生产 preflight_before_claim 明确因未登记权威拒绝、无 app/claim/ledger 新建。接受边界只有未签两槽交接与生产拒绝回执；独立签发仍待授权方。任何新偏差保留首错并另轮。此次只存计划。

## 输入 SHA‑256

- `1cacfe20215a883cf5ba68834852b48fea630a48debc29772c8af6e4ed0151f2`  `cache/research/proposal-all-tests-sol62-20261130/g1-independent-release-handoff-20261204-02/other.argv`
- `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865`  `cache/research/proposal-all-tests-sol62-20261130/g1-independent-release-handoff-20261204-02/other.exit`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `cache/research/proposal-all-tests-sol62-20261130/g1-independent-release-handoff-20261204-02/other.json`
- `38289db35a9067ae45dd2bae134ecd38c3e29cfe2ea46c1ac80a122aac351598`  `cache/research/proposal-all-tests-sol62-20261130/g1-independent-release-handoff-20261204-02/other.stderr`
- `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865`  `cache/research/proposal-all-tests-sol62-20261130/g1-independent-release-handoff-20261204-02/shape-diagnostic.exit`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `cache/research/proposal-all-tests-sol62-20261130/g1-independent-release-handoff-20261204-02/shape-diagnostic.json`
- `d1f492b0fba8d8807b11b6b781dd75d9f8482ac70c31bfd392dc6d313bc9220c`  `cache/research/proposal-all-tests-sol62-20261130/g1-independent-release-handoff-20261204-02/shape-diagnostic.stderr`
- `6d3d68e5c97d457b992e659d0c63f27b8fc9c8891a86f3e608a844980960d758`  `/tmp/bigsmall_g1_release_handoff_read_v2.py`
- `a336c148e33b03798a844148f5df8eecf25615566ca9b909b62ba94a7770fb28`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g1-handoff-render-disabled-import-20261204/plan.json`
- `80c6fba0a7028a629e4de4c1b860d5738e1d7233c682d4b65b4a7d1e0e175059`  `cache/research/proposal-all-tests-sol62-20261130/g1-worker-assembly-02/builds/01f2a8cdbc28069faf05c49ec03da9187726a3954a9aa6584a45188af0d46ebc/runtime-source/scripts/graduation/g1_training_external_prepare.py`
- `9f7188c65a417771bf1112445a2731e314d8150167262262a56b2869e870a2fb`  `cache/research/proposal-all-tests-sol62-20261130/g1-worker-assembly-02/builds/01f2a8cdbc28069faf05c49ec03da9187726a3954a9aa6584a45188af0d46ebc/runtime-source/src/cloud_edge_robot_arm/research/native_calibration_collection.py`
