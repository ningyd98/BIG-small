# 请求成本与物理判据读回增补

## 原始 RED

父任务报告 reader 第 106 行在第一次成本记录处触发 KeyError(input_tokens)，/tmp/bigsmall-g3-plan-loss-readback.K3YyLQ 未生成输出。保留终端失败记录及原目录。原 costs.json 与历史 RequestCost 各有 12 个实际字段，本轮固定其确切名称。 首次成本 RED 的工具收据为 a01c21。独立无网分支已通过数据库校验，至 reader 第 206 行另触发 CompletionCriteria 缺两个必填参数的 TypeError，工具收据 b66776。

## 限定修改

在 read_request_loss.py 内仅修改成本/响应校验及下述两个判据构造调用。在历史导入环境中比较 set(cost) == set(RequestCost.model_fields)，再 RequestCost.model_validate(cost)；校验 monetary_cost is None、TIMEOUT、零接收、30325 发送和正的 30.536 ms 时间差。保留同 request_id、provider_version、model_role 绑定，wire response_present=false、response_path/response_sha256=null、零接收，核无 response 文件。维持完整网隔离、strace 与同帧请求逐字重建。成本 null 仅表明无金额记录。

## 相邻契约

已静态核 request_settings 含 model/chat_path/image_size/coordinate_system/generation_parameters、policy.instruction、source-frame.observation 的 id/checksum、raw manifest/ledger、物理样本和结果字段、操作 kind/phase/error_type/step、evaluate_evidence 及 _inside_region 签名。其余值、跨件关联与数据库一致性留给原两次独立冷读。

## 执行与验收

先复核本计划输入与前轮 705 件 manifest，两份隔离副本在新私有输出目录按前轮只读条件分别跑一进程，前后复核原件哈希；要求两进程各自 exit 0、输出一致。以副本中的内存负控添未知字段/删字段时拒绝；维持缺步负控。保留原 RED。仅核验 reader，无 worker/模型/物理重启。其余不一致按新根因停下。正式 G3 增量为零。

## 物理判据

按运行源码 execution.py 第 2262 行原样构造同一个 CompletionCriteria(object_id="object", target_region_id="target_region")；物理判分与删步负控共用此对象。维持原先 evaluation_start_step、所有默认阈值、原样本及完整 outcome 的逐值对照。

逐件 SHA256 与 12 个字段名见同目录 plan.json。
