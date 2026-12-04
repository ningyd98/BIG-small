# G1 两槽独立签发交接

## 现况与重复检查

当前 runtime-build.json 的实际 SHA 等于代号 01f2a8cdbc28069faf05c49ec03da9187726a3954a9aa6584a45188af0d46ebc；其 runtime_files_sha256 包含实际 release 模块。固定公钥 None；当前 uid 的 passwd home 对应的独立 training-release 目录未见。已有 assembly、部署 01/02、逐槽 request/recipe、跨根比较和生产拒绝。02-primary 与 02-cold 是同根独立读回；01-primary 才绑定另一绝对 execution-ledger 根，authority-current 的 verified 私有件也绑定 01。已定位的权威读回没有已签合并授权。后续先查既有私有交接索引/schema 为 g1.training.two-slot-request.v1 的同根规范字节；若已存在且绑定相同则引用原件，只补缺少的读回和索引。

## 两次独立只读执行方案

仅在当前可核挂载、禁止网络/输出到源路径、禁创建 DB/claim/ledger/app、无设备与无训练条件下，用两个全新 -B Python 进程，固定同一 02 runtime-source 的 sys.path 与模块 __file__/SHA，真实调用 batch_request(tree,derivation,optical_batch) 和 request_for_slot，绑定 assembly receipt 中 derivation 75656b5036340d5b61d9dc8a29abf8eb5b07a82ab2e1007f98998d6315945560、optical af286d6d22b7e913096c21c25537e2afb7a84debecd2ea21f919d3fe162be9e0。核 fit-a/90101、fit-b/90102，真实 protocol/allocation/measurement 及 recipe 规范摘要，逐项与 02-primary 原件核对；合并两槽 requested_attempts=2、granted_attempts=0、dispatch_ready=false。两进程只允许向不同私有 receipt 根输出，由宿主冷比规范结果。以 independently_approved_sha256=None 及故意不匹配摘要调用 verify_requested_scope，均须报 no matching independently approved request digest。内部自算匹配摘要最多只证明字节相等，禁止标为独立批准。每槽各走真实 preflight_before_claim 至 require_execution_release→verify，预期 no registered development training release authority。查注册 settings 非空，拒绝必须发生在验签入口；记录只读审计、调用点及前后 app/DB/ledger/claims/protocol 路径状态并核零创建/零初始化/零派发；若现况变更，停并登记。

## 另一根对照

在 01 实际 runtime-source 另算相同 generation/derivation/batch，比较同槽绝对路径 tree.parents[2]/execution-ledger/<batch>、request_sha256 与 recipe_sha256，并核其余具体差异与原比较记录。02 的两次读回必须一致；01 的请求不得充当 02 的授权。将另一根摘要传入 02 的 verify_requested_scope 应拒绝。另核资源后续 require_execution_release 明确比较实际承诺的 request 与消费目录。当前无公钥导致生产先在配置处拒绝，不声称已动态走到后置跨根拒绝。

## 信任锚与顺序

只有已获授权且独立于 worker 的签发方可确认 Ed25519 公钥来源、身份、指纹及登记权限。仅交换公开材料；禁止探测私钥、生成替代签名或用模拟测试钥匙。将来若获真正登记授权，须另行评审修改冻结源码中的公钥、重算 runtime_files 和 runtime-build、重新双部署和准备新代两槽衍生/光学/资源承诺、固定唯一目标部署的绝对账本，再双读最终 request 与 recipe 后提交独立决定。源码变动已由 runtime_files_sha256 锚定，runtime-build 字节 SHA 为代号，而请求及 recipe 绑定代号/来源；旧代摘要在登记后失效。禁止先签现代再换公钥。实际签发条件须由独立方而非运行方核准。

## 配置边界与最小交付

独立配置由固定 passwd home 下 approved.json 的完全相同规范字节与 approved.sig、内置 Ed25519 公钥验签。_slot 查 domain、整型起止窗口、两固定槽、同消费目录、不同 protocol 目录与 request 摘要，逐槽复核 schema、released_assignment、recipe 与请求摘要；资源层另查 prepared request 和绝对 ledger 绑定。verify 查原发放位置及 protocol；consume 另要求 owner 私有 0700 类约束并独占落 claimed 文件。配置未直接签 batch_request 的总 SHA，合并摘要比较与 detached 签名不可互代。本阶段仅允许新私有合并 unsigned request、逐槽映射与两次拒绝收据；公开只给 schema/代号/摘要、零次执行和 WAITING_FOR_AUTHORIZED_SIGNER，不公布绝对账本、完整 private recipe 或凭据。未注册、未发放、未消费、未达正式 G1；计划阶段只写两文件。

## 输入 SHA‑256

- `834d29f47f1451f47867f35bc09e888bea8d15646abbaf6985c55d78b4e67ba8`  `cache/research/proposal-all-tests-sol62-20261130/g1-worker-assembly-02.json`
- `b61d3f262ccafa66509f78e2eebdaff13cad8c39c14684538b08608a10fcb923`  `cache/research/proposal-all-tests-sol62-20261130/g1-worker-deploy-02-primary.json`
- `539309fb5f593cf5747e15573b12e8d67982c20c582b578d18a794d5ce6c4cd4`  `cache/research/proposal-all-tests-sol62-20261130/g1-worker-deploy-02-cold.json`
- `4b0d9449257455f9d2427fa47118853a70de344bcbb2b9a2aa04dac2b1ffda2f`  `cache/research/proposal-all-tests-sol62-20261130/g1-worker-deploy-comparison.json`
- `b002e29e387cdfbdbae89743c11576af3b36a53199876ec9db91e8f130c303ac`  `cache/research/proposal-all-tests-sol62-20261130/g1-authority-current-readback-01/verified.json`
- `241579a61bec6d54b580534e9ab30a7a09be5bef94068de192ed216ca557641b`  `cache/research/proposal-all-tests-sol62-20261130/g1-worker-deploy-02-primary/fit-a-recipe.json`
- `404679d3a668ecb6a88eb470f24294bb97b2f835ea78582d36d1cfe3b00ef622`  `cache/research/proposal-all-tests-sol62-20261130/g1-worker-deploy-02-primary/fit-a-request.json`
- `cdacaded2109067b7f1f3e045a789c32f4ec9b5e6eeedc262d52e95efb430256`  `cache/research/proposal-all-tests-sol62-20261130/g1-worker-deploy-02-primary/fit-b-recipe.json`
- `a615d71bc819637187d82821585b6de4144c39d7670f2068ccf79338a29debe8`  `cache/research/proposal-all-tests-sol62-20261130/g1-worker-deploy-02-primary/fit-b-request.json`
- `241579a61bec6d54b580534e9ab30a7a09be5bef94068de192ed216ca557641b`  `cache/research/proposal-all-tests-sol62-20261130/g1-worker-deploy-02-cold/fit-a-recipe.json`
- `404679d3a668ecb6a88eb470f24294bb97b2f835ea78582d36d1cfe3b00ef622`  `cache/research/proposal-all-tests-sol62-20261130/g1-worker-deploy-02-cold/fit-a-request.json`
- `cdacaded2109067b7f1f3e045a789c32f4ec9b5e6eeedc262d52e95efb430256`  `cache/research/proposal-all-tests-sol62-20261130/g1-worker-deploy-02-cold/fit-b-recipe.json`
- `a615d71bc819637187d82821585b6de4144c39d7670f2068ccf79338a29debe8`  `cache/research/proposal-all-tests-sol62-20261130/g1-worker-deploy-02-cold/fit-b-request.json`
- `acffdb28cffdda997e1168ab43c5e62cc273b3d99edf764e0f4c6768396a9a84`  `cache/research/proposal-all-tests-sol62-20261130/g1-worker-deploy-01-primary/fit-a-recipe.json`
- `a633e04544adbc694a5f8d88a4a98cdb06ab420cd094d5dbadb5459364385172`  `cache/research/proposal-all-tests-sol62-20261130/g1-worker-deploy-01-primary/fit-a-request.json`
- `36b47ded99abc361b0bf71cdc075270d028ededcd9900f6cb7b3c5533340cec0`  `cache/research/proposal-all-tests-sol62-20261130/g1-worker-deploy-01-primary/fit-b-recipe.json`
- `055e2d88452c49804336f1b72d2fa3d8773cf39ea2cd22aa0a4cacf7f1469982`  `cache/research/proposal-all-tests-sol62-20261130/g1-worker-deploy-01-primary/fit-b-request.json`
- `01f2a8cdbc28069faf05c49ec03da9187726a3954a9aa6584a45188af0d46ebc`  `cache/research/proposal-all-tests-sol62-20261130/g1-worker-assembly-02/builds/01f2a8cdbc28069faf05c49ec03da9187726a3954a9aa6584a45188af0d46ebc/runtime-source/runtime-build.json`
- `b4141d3ae116fc65eb47692430ab66492e78dca7d9d640fdd8e113e7fc32b802`  `cache/research/proposal-all-tests-sol62-20261130/g1-worker-assembly-02/builds/01f2a8cdbc28069faf05c49ec03da9187726a3954a9aa6584a45188af0d46ebc/runtime-source/src/cloud_edge_robot_arm/research/training_execution_release.py`
- `6ad06d90e442abca0ec7200e2dedfd77453c8e957dbb07892d8cdc8d9924e0a3`  `cache/research/proposal-all-tests-sol62-20261130/g1-worker-assembly-02/builds/01f2a8cdbc28069faf05c49ec03da9187726a3954a9aa6584a45188af0d46ebc/runtime-source/src/cloud_edge_robot_arm/research/native_collection_resources.py`
- `2df4b65788638585cbb1a06f23ed08aecdfb9ba7479f8746cfdca34ace464536`  `cache/research/proposal-all-tests-sol62-20261130/g1-worker-assembly-02/builds/01f2a8cdbc28069faf05c49ec03da9187726a3954a9aa6584a45188af0d46ebc/runtime-source/src/cloud_edge_robot_arm/research/training_contract_digests.py`
- `facbd426a68d80dd4a4b084818cdc15405e19616a7c87310fd75322a0f268c4c`  `cache/research/proposal-all-tests-sol62-20261130/g1-worker-assembly-02/builds/01f2a8cdbc28069faf05c49ec03da9187726a3954a9aa6584a45188af0d46ebc/runtime-source/scripts/graduation/g1_training_execution_contract.py`
- `9fe57fc61086100fb1fa6ec0ab2b1c54873cd4f8c5a4be66681cf1be64e1c275`  `cache/research/proposal-all-tests-sol62-20261130/g1-worker-assembly-02/builds/01f2a8cdbc28069faf05c49ec03da9187726a3954a9aa6584a45188af0d46ebc/runtime-source/scripts/graduation/g1_training_candidate.py`
- `80c6fba0a7028a629e4de4c1b860d5738e1d7233c682d4b65b4a7d1e0e175059`  `cache/research/proposal-all-tests-sol62-20261130/g1-worker-assembly-02/builds/01f2a8cdbc28069faf05c49ec03da9187726a3954a9aa6584a45188af0d46ebc/runtime-source/scripts/graduation/g1_training_external_prepare.py`
