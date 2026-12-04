# B0 根目录改名后的后续读取回执

first AB 已过来源/角色前置。root_rename 在首次观察内检测身份变化后，下一次观察进入生产 publication_guard，于原 /out/root_rename/jobs.sqlite.publication.lock 的 open("a+b") 抛 FileNotFoundError(errno=2)。通用 rejection 仅捕获 ValueError，故回执脚手架退出，stdout为空且未输出完整统计。保留整个 first。

仅在私有 sibling run_owner_cases.py 的 root_rename 后续读位置处理：先证本次 writer 成功、原目录消失、新目录与原锚定身份相同、第一次身份变化已按预期拒绝。再执行一次原 observe，要求 type(error) is FileNotFoundError、errno==ENOENT、filename 精确为该 fixture 原目录的 jobs.sqlite.publication.lock。完整保存类型、errno、filename、原文与阶段。正常返回、错误阶段/路径/其他 errno 或类型一律失败；不改通用 rejection、不重建目录或锁、不动候选与生产读写。

先作无业务局部负控（错误路径、其他errno、同异常在别的场景均不得签收）。重新核源与角色后在全新输出根按父轮完整 AB/BA、原计时与双冷读执行。每臂应有自然退出、完整结果和路径拒绝证据；首次已走过的步骤不能补作时延样本。禁止联网、真实业务或原件改写。

## 输入 SHA256

- a160f02a3cb0191d30ee97ca116547fa7dfa27e817a268a89a51d9c90eb37f25  /tmp/bigsmall-b0-owner-release.uDl8mT/first/AB/stderr
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  /tmp/bigsmall-b0-owner-release.uDl8mT/first/AB/stdout
- 6a5b23604c7902b15a8f06992afa9163dd53520639f572c7dd33c4d541a9e5b4  /tmp/bigsmall-b0-owner-release.uDl8mT/first/AB/host.json
- f341a2d2ca5305ee60b0f2f43e075ef8e4b63919799b5f3a14b47f36356935d2  /tmp/bigsmall-b0-owner-release.uDl8mT/first/program.json
- e558e88947e9c97585296615c9f093b24c1b06e73ddf49a23b12d0565c418a69  /tmp/bigsmall-b0-owner-release.uDl8mT/program/run_owner_cases.py
- b32a40f10a54bf045847247702805d4a6d5230352ac080843c12e7ab622099be  /tmp/bigsmall-b0-owner-release.uDl8mT/program/probe_owner.py
- a995e44d0a18ca0560caa46b05215ccff68aa76884b1ad015c1a66ed41575cb5  /tmp/bigsmall-b0-owner-release.uDl8mT/program/launch_owner_cases.py
- e6e27a825893af569e4dccb533c59c334a399731e0abfc84967fc04772bee1b5  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-fresh-owner-release-snapshot-20261205/plan.json
- 03db3633bd25f15fc746ebe8c45c282de43f1a9b2111983bac633b6ce59edf62  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py
