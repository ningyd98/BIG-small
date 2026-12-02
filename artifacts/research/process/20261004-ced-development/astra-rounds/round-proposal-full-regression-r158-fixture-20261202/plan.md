# R158 阶段标识及只读 golden

gpt-6.2-astra · 仅计划

1. 预防性补充：读取当前既有入场文件，项目根及 tests 目录没有 conftest.py；tests/__init__.py 仅文档，当前审核插件和 launcher 没有为 R158 注入这些值。直接下标没有默认值。_b_t2_attempt 对命令标签用 .get，但 finally 对 BIGSMALL_R158_T2_RESOURCE_DIR 强制非空；缺失会遮住主异常。_b_legacy_sources 的 BIGSMALL_R175_RESOURCE_DIR 可选，对照原正式观测应配独立空目录。区分必需断言、可选记录和外部 pytest 插件，运行前核对实际注入环境的白名单与来源。

2. 旧 resume.py:225 显式 BIGSMALL_R158_COMMAND=final_new23 且 BIGSMALL_R158_LEGACY_GOLDENS 指向 R373 已冻结的 legacy-goldens.json，16种 legacy payload，SHA256 10452e376a00b1672d540fc1332c6beeeaa42b6cff44f03f425531e26a5d0c38。test_b_legacy… 的 t1_red 分支会独占新建 golden，t1_green 与 final_new23 只读比较；本轮只准 final_new23，前后字节和 provenance 必须相同。全程每片独立预建0700的 T2 和 R175 空目录，T2 以 nodeid SHA 独占写入；读取已有 UTC launch-intent 及实际 case.command_id 作为正控。保留外部数据、私有空 vault、软件 EGL 双锁、断网无硬件、无付费条件。

3. 下表逐项直接绑定八个 standard-08 节点与独占 UTC 两项的历史 PASS JUnit、业务来源标识和原 case 记录名。这些名称为源码传给 grounding 的键；没有可用环境变量替代节点参数或随机种子。前述八项只是直接读取 phase/golden 的节点；完整 T2 资源 sink 的同模块调用范围另见 JSON。旧 case 确有文件方可标为实际读回，历史 JUnit 与本次成绩分开。标准片若观察到新红先封存完整终态，不能把尚在运行的 setup 当成功或失败。

4. 资源空闲时在新私有 current-5191-full-regression-r158-fixture-01 中先用独立小目录核 legacy exact 与 frozen golden，并核一条 terminal fault exact 的真实 case.command_id/observations及 T2 sidecar。继任只对原出现缺配或在同根因下被中断的片，在全新 tmp/DB/vault/T2/R175 里完整重放 standard-08 原 selector；两 UTC 如需接续各自独立节点、够长预算（历史约31/29分钟），无需为证明配置先单独跑一次。已有活动原 wave 不注环境、不动锁。核完整 JUnit、phase、terminal、每项 T2 名字/恢复、case 结果和 golden SHA；未完成一律单列，组合对账保持5191精确唯一。

| 分片 | 节点（均属 test_operational_runtime_closure.py） | 固定夹具标识 | 历史时长（秒） |
|---|---|---|---:|
| standard-08 | `test_b_legacy_v1_v2_codec_bytes_and_utc_rules` | legacy codec / 16 canonical tags | 0.809 |
| standard-08 | `test_private_startup_to_transaction_grounding[memory]` | memory:startup | 242.634 |
| standard-08 | `test_private_startup_to_transaction_grounding[sqlite]` | sqlite:startup | 240.424 |
| standard-08 | `test_b_terminal_publication_confirmation_fault[commit_close]` | terminal:commit_close | 232.995 |
| standard-08 | `test_b_terminal_publication_confirmation_fault[prior_bound]` | terminal:prior_bound | 233.147 |
| standard-08 | `test_b_public_confirmed_publication_control[memory]` | memory:confirmed | 233.604 |
| standard-08 | `test_b_public_confirmed_publication_control[sqlite]` | sqlite:confirmed | 239.452 |
| standard-08 | `test_b_terminal_publication_confirmation_fault[confirm_timeout]` | terminal:confirm_timeout | 241.041 |
| utc-memory | `test_local_new_schema_ignores_utc_jump_but_external_does_not[memory]` | ['memory-1', 'memory1', 'hard-clock bound'] | 1885.990 |
| utc-sqlite | `test_local_new_schema_ignores_utc_jump_but_external_does_not[sqlite]` | ['sqlite-1', 'sqlite1', 'hard-clock bound'] | 1750.900 |

证据、精确节点及输入 SHA256 见 [plan.json](plan.json)。
