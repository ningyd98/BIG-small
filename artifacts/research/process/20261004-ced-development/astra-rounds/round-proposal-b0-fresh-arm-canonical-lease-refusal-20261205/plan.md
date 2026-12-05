# B0 撤租拒绝原文对齐

独立生产读取器回执记录 activation_before=true、job_after=RUNNING、lease_released=true，拒绝原文为 unique live job lease required。原夹具第138、139行将取消和撤租映射到了同一原因。先前 forward 启动失败止于签发权限检查；撤租证据来自单独原读回。

实施时先核输入 SHA。在新私有 sibling 复制原夹具，仅将 scenes["release_lease"] 的期望改为 unique live job lease required。逐字 diff 限一行，cancel 仍为 worker job identity/status/lease source invalid。原始回执、签名源、生产读取器及已批准权限计划保持冻结。

沿父计划在 umask 077、0700 新空目录中分别独立运行 forward/reverse。每次保留真实 writer 提交、首个健康读、提交后首次拒绝的原因和时间、原双流与退出状态。两次均须覆盖原11项及可写根负控；冷读逐字核撤租和取消各自完整原因，拒绝互换、缺项、意外通过。仅留白名单回执，私钥不读取或归档。新异常封存并暂停相关步骤。MuJoCo 四臂另行准入。

## 输入 SHA256

- `89417d8f8bc1f4eb1d955bf4b6893998935a0a583671c5f3ca851e9d93df5ef3` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/lease-release-source/original-reader.json
- `3f1f5d7a11a793f9580e247d71720a6596c74a5ef8be6475412acd22a04044d9` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/tools/read_arm_controls.py
- `8f61639305b283e1da09dafcf7fdc8e2fc821cac4c0ec33ff4469e2b2eb6b0d7` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/controls/forward/stderr
- `1f771bb32692012d511c2f3aa40123930b2d00db7057b8fdecfc1329af105749` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-fresh-arm-control-launch-umask-20261205/plan.md
- `99394d34cb491f75afb56bed406c34687ef2527c8c03e325f2439889e39ee8ff` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-fresh-arm-control-launch-umask-20261205/plan.json
