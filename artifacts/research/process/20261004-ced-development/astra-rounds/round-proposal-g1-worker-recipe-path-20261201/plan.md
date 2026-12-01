# Astra 计划 · 按真实部署根验证未签训练配方

## 路径相关性的证据

原计划要求两次独立装配均得到相同 generation 与规范配方。首次实际生成 01f2a8cdbc28069faf05c49ec03da9187726a3954a9aa6584a45188af0d46ebc，当前仅有源码装配证据。实际子代 g1_training_execution_contract.request_for_slot 先 resolve(tree)，随后在请求 protocol.training_resource_ledger_directory 写 str(tree.parents[2]/"execution-ledger"/batch)，再 encode 后用整个请求的 SHA256 调 bind_commitments。TrainingCommitments.protocol_sha256 原样传入 materialize 的 settings.registered_training_execution_request。任意两个真实部署根不同，该绝对路径及其已注册承诺就不同。materialize 的模型、标定目录则明确 relative_to(tree)，allocation/derivation 标识由实际字节确定。本次以静态逐层核实识别部署语义，尚未把第二次编译结果记为成功或失败。

## 限定改动与输入

保留上一轮计划和所有原件，沿用其软件绑定、无签发等所有独立验收。仅为原验证程序增加根目录感知的只读比较/测试、配置明确的独立构建和两个新进程的 canonical 输出。禁止修改 request_for_slot、绝对账本、编码/摘要、release reader、配方字段或实际保护。不重写部署路径、假挂载、使用符号链接伪造相同路径，不将对比用的差异解释返回给系统作为可用配方。第一构建锁和请求编译器/承诺校验器及配方编译器 SHA256 已核实。

## 两个独立装配

保留原第一部署 A，选择实际 resolve 后不同的空白新部署 B，使用相同源码和组装工具。独立 check_tree 核对全部清单字节及 generation，并在 A/B 各自通过生产一致的 prepare-only 派生，比较规范 derivation bytes/hash、每槽父与光学 allocation/protocol bytes/hash、光学 batch/测量承诺、角色与零授权。相对模型和标定文件内容相同，绝对 source_root 作为路径元数据分开记录。原运行目录的不同不能解释任何额外上游内容差异。

## 每处部署的可重复性

在每个 A/B 部署的同一绝对 tree、同一 derivation 与 batch 上，两个全新、彼此隔离的 Python 进程只导入该子代源，分别对 fit-a/b 调 request_for_slot 与 compile_recipe，按原 encode 和 nc.canonical 记录各自原 bytes 和 SHA（2 根×2 进程×2 槽），不得复用跨根 Python 模块缓存。对同根同槽两次实际请求和配方用 cmp 严格字节相等；每项进一步验证原 _check_protocol_sources/select_native_resources。根下派生须使用正规的 prepare-only 文件接口，避免验证脚本同时写同一发行文件。保留根真实绝对路径和逐次原件。

## 跨部署路径归因

先比较两根未加工的真实请求/配方 SHA，保留不等报告及完整逐字段 diff。对每个槽独立从实际 tree.resolve().parents[2]、字面 execution-ledger 和原光学 batch 算出期望 ledger，逐根核对完整绝对路径。用原请求 canonical 编码的原始 bytes 各自算 SHA256，逐一等于真实 commitments.protocol_sha256 和 recipe.settings.registered_training_execution_request。两槽分别验证；原始请求仅允许 ledger_directory 叶子不同，原始配方仅允许 settings.registered_training_execution_request 不同，其余叶子和 schema/时间预算/角色/执行许可/分配全部逐项一致。若产生 batch_request 类附加汇总，逐槽请求 SHA 的完整派生链单独报告，不用汇总代替真实原件。若发现未预测差异，封存未改动原材料，再由 Astra 规划；拒绝擅自增加白名单。仅作负测的篡改路径/错槽/配方请求摘要必须被检测。禁止将标准化、删除字段或打补丁后的文件充作真实签发输入。

## 交付边界

登记两根×两槽×两冷进程、真实 generation/derivation/batch、输入与输出 SHA、路径和差异清单，分别报告同部署与跨部署验收。可公开精简派生证据；完整含机器绝对路径的规范原件依原项目边界在本机留存，提交时审核。实际训练发行、消费、积分、硬件和云请求本轮均 0。此前真实 worker 反馈/命令绑定测试仍须独立验收。若勘核通过，提交明确路径并核对本地、上游和远端 SHA。

## 新验证入口

指定独立私有目录，每次写入独立文件。

```bash
ROOT="/home/ningyd/文档/ChatGPT/BIGsmall"
R="$ROOT/artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g1-worker-recipe-path-20261201"
W="$ROOT/artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g1-worker-brake-activation-20261201"
CAND="$ROOT/cache/worktrees/harness-candidate-v10-phase2-20261121"
PYTHONDONTWRITEBYTECODE=1 "$ROOT/.venv/bin/python" "$W/build_worker.py" --candidate "$CAND" --plan "$W/plan.json" --private "$NEW_PRIVATE_ROOT_B" --output "$R/build-b.json"
PYTHONDONTWRITEBYTECODE=1 "$ROOT/.venv/bin/python" "$R/verify_recipe_paths.py" --plan "$R/plan.json" --build-a "$ROOT/cache/research/proposal-all-tests-sol62-20261130/g1-worker-assembly-01.json" --build-b "$R/build-b.json" --raw-output "$NEW_PRIVATE_RECEIPTS" --output "$R/comparison.json"
```
