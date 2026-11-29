# 修正开发计时探针读取的安全上下文字段

上轮探针在动作前访问不存在的 step_started_at_mono，7 次采图、零命令，原失败已封存。构造器将该入参写入 SafetyContext.step_started_at。仅修订本轮探针字段，并用真实 SafetyShield 和普通 SafetyContext 执行同一包装器，逐项对照原 pre_check、post_check 及起止时钟。原 RGB-D 实现与安全门保留。

输入 SHA256、作用域和预算见 plan.json。软件预检通过后，以独占 EGL 执行一个新命名静态开发作业，核对原 5 秒门、动作跨度和前后边界开销。两次冷读回，保留首拒。正式、整机、硬件、独立评分和真实远程为零。
