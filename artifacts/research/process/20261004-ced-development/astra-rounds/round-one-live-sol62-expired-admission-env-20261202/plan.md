# 真实过期拒绝单次请求准入环境修复计划

制定模型 gpt-6.2-astra。

免费真实预演及双冷读已过，云龄 10.815036s、本地 0.307251s、1966 步、零请求。首次付费启动 exit 2，run_expired.main 在 exercise 前的 pair.base.load_planner 抛 SINGLE_CLOUD_REQUEST_NOT_ADMITTED，paid/raw、paid.claim 均未生成，尚未消耗实际传输。

run_recovery.py 的组合守卫比较 planner.allow_paid 和完整 generation_parameters。service.visual_planner() 仅在 BIGSMALL_VLM_ALLOW_PAID_CALL 的小写值为 true 时设置允许。历史真实准入公开双读记录 with_flag=true、without_flag=false，0 API 次，profile-4f24f5330ad644ad、gpt-6.2-sol、low/4096、snapshot 355c20b30a9f703f5b2f4ab3954fb559724ff12a6c5fd0771c248a9822e1c84d；历史与当前原因分别取证。单凭此次组合异常不能断言本次是哪一支。

保持失败进程同宿主/cwd/vault/隔离解释器/EGL 及 REAL_MOTION_DISPATCH_ENABLED=false，先在禁止传输的独立控制进程读取原标志是否 true、同一 service.visual_planner 的 allow_paid、profile/model、enabled、secret_present、官方 HTTPS/path、已脱敏快照摘要及完整生成参数；另一个同条件进程仅在其自身环境设置 BIGSMALL_VLM_ALLOW_PAID_CALL=true，读取同一字段并调用原 load_planner（到返回为止）。仅白名单结果，零 API，不调用测试连接/推理，不枚举环境或读取密钥。只有前者 allow_paid=false、后者 true、参数严格 low/4096、其它字段摘要一致且原入口通过，才能认定单一原因。任一参数漂移或证据不支持即冻结，禁止改 profile、预算、源码或临时 mock。

只为一次已授权子进程显式恢复原付费标志，不持久化、不改 runner/reader/source；保留首次原始输出和所有已通过预演证据。该变量只决定 visual_planner 的付费能力，免费路径 planner=None 且禁止网络；若源摘要、物理角色、EGL renderer/设备或宿主上下文改变，先另设全新免费命名空间按上轮同宿主完整复证，不能以历史成功代替。

原免费证据和当前环境合格、确认新付费槽仍无 paid.claim/paid/raw、无并行 writer 后，原命令和宿主 EGL 选择、时限、停稳、合同、本地门保持原样，日志用新的 paid-admitted-01 前缀独占创建。只启动原 runner 一次，由其先原子占槽再实际发送；禁止放宽额度、传输重试或补发。若占槽后失败即冻结，按前轮负样本边界记录；环境控制、预算占用和 API 消耗分别报告。

保留两个零请求准入读回及实际进程 exit/原始证据，依上轮对真实模型收发、云 10s/本地 5s、无恢复派发、末态和重复独立冷读执行验收。新计划外失败先制定 Astra 计划。本轮仅允许制定计划，不发起真实请求。

## 输入 SHA256

- `5c69ead9166d2b9940fa711606aa2c5c6a7c1ac924ed334bcf9291565df82a49` artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-sol62-expired-refusal-20261202/plan.json
- `25add6f6b61c8c67ad10af9e68c41ea38619b52e37563cd38fc34aed30f1651f` artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-sol62-expired-refusal-20261202/run_expired.py
- `356dd98c0e4ae8d5a3686bd7940ac372f557c93a3c708ec3be94eebc3453dd72` artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-sol62-expired-refusal-20261202/test_expired.py
- `12025578006634367a7d6df294a89cc80194699056f5607f269df26336539648` artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-sol62-expired-refusal-20261202/read_expired.py
- `57f06394b4fa161dc523461f8402b993f941d0cefb9d187dcb65f1308c6462bb` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-sol62-paid-env-20261201/plan.json
- `da4ea08835764b43e2adb813ef8ab6805806d6a7ef262edff08597ebe413bf83` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-sol62-paid-env-20261201/paid-environment.public.json
- `da4ea08835764b43e2adb813ef8ab6805806d6a7ef262edff08597ebe413bf83` cache/research/proposal-all-tests-sol62-20261130/g4-pair-paid-env-proof.json
- `2f9244aa5a03e8c0e874d78d85da22d2a62c563696679134861ed68cd5a6ac37` artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-ttl10-20261130/run_recovery.py
- `f41ac5606e0c363df7c6af8eb556b4e6a4e59143689f01b69b960d9873a871b7` src/cloud_edge_robot_arm/model_control/service.py
- `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865` cache/research/proposal-all-tests-sol62-20261130/g4-sol62-expired-refusal-01/paid.exit
- `abe2e05b0f6a7dfcd82b13b537058e884d56d586180f7cde6ab78ca35f02ad6e` cache/research/proposal-all-tests-sol62-20261130/g4-sol62-expired-refusal-01/paid.stderr
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` cache/research/proposal-all-tests-sol62-20261130/g4-sol62-expired-refusal-01/paid.stdout
- `f7fcf509f9439ca4c123130b42c6976b6e9631838b9ea98afbe17abcbf7e07c5` cache/research/proposal-all-tests-sol62-20261130/g4-sol62-expired-refusal-01/free-a.json
- `f7fcf509f9439ca4c123130b42c6976b6e9631838b9ea98afbe17abcbf7e07c5` cache/research/proposal-all-tests-sol62-20261130/g4-sol62-expired-refusal-01/free-b.json
- `7ef2f62596b34957efe57ad71b43284f96d838daf52bec8002d030160c384ebf` cache/research/proposal-all-tests-sol62-20261130/g4-sol62-expired-refusal-01/egl-diagnostic/escalated-context.json
- `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865` cache/research/proposal-all-tests-sol62-20261130/g4-sol62-expired-refusal-01/egl-selected-device
- `b7e0a502a17a4318d81f3cdde9d295e8c303c7dba54af4c936903a7c61f17fca` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-sol62-grasp-prefix-20261202/independent.public.json
