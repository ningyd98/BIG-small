# G1 端翼训练运行树与树外准备子件

基线 4f6e25f85fe52273e5fbfc0c114ce2496e8b58ff。计划先于实施。旧两槽仍提交 4a157620…；上一轮实际树为 511b159c…，原 clearance_sources 拒绝这组代际。计划、旧读回和原件继续保留。

**重组。** 从原单树 511b159c… 的完整 2091 项开始，逐项核对原清单；以 84ec519b 为源码三方基准合入本轮基线之间的 19 项训练、相机、原生 worker、视觉、保护与预算变更，再纳入准备读取与构建器源码。原装配单树内已有的 dynamic_vision 与 guarded_clock 特化逐处移植；含 self.registration.marker_family_id 的 provider 在有效源上通过原光学准备检查。抽出原 G1 install_build 的原子装配和文件验证，默认发布入口仍执行其原 schema 检查。本轮独立新树有 2097 项。两次在不同根目录真实重组，均得到同一代际及派生摘要。

|对象|SHA256|
|---|---|
|实际运行代|c44bbdb4be416ebe13185906b62d4a2f9f9e68fb469bfe2640cddd543d75948e|
|原准备父链至新代的派生凭据|49baafe717eef199595838df7e2a409dde12c2c97107e1d1461401b0a2f37e3c|
|树外双槽准备批次|c4fe2fe2bf8b570e9efa1e71b9132a2df9f31c1c365afb2845042986a9189407|
|fit-a 两动作测量合同|4e2536fc4ddf724d74100400a99310610dbed22f50620d91be3a5e6aa076981c|
|fit-b 两动作测量合同|5fbb65ddfffe0887b6994bec5ac3d348beaed5135c4441402e698f654af5df16|

本地实际交付位于 experiments/results/g1-training-external-optical-issuance-20261130/。builds/<实际运行代>/runtime-source 是单一运行树，derivations/<派生摘要>.json 承诺新代和原发行索引。optical-preparations/<批次摘要>.json 指向两份分配和两份协议的内容地址；batch-final.json 载有全部子 SHA。启动协议子件保留固定角色、种子、scene、资产、标定、原合同与实际测量合同的父承诺，新协议的测量合同 SHA 由树外批次提交。原生 source role 的 SHA 更新为实际树字节。子件上 case.attempts 和 attempts_authorized 均为零，dispatch_ready 为 false。prepare 借出对象明确拒绝 worker job。原资格、槽分配和曾授权次数没有消费或修改。

**验收。** 两个 -I -B 独立进程分别从两棵独立重建的树调用正常 prepare_candidate，并用显式 optical_batch_sha256 选择外部子件。原指纹校核覆盖全树，读回另核查实际导入的 249 个项目模块的路径和 SHA。两槽均通过 clearance_sources、原八动作父校核及两动作编译。fit-a/fit-b 分别固定种子 90101/90102。bind_allocation 使用真实子件、标定、资产、scene 与明确标识的 OFFLINE-SOFTWARE-FIXTURE episode 通过；真实 RESET、certificate、曝光和同作业证据仍为空。两进程输出逐字节相同。交叉调换协议、重放前代批次、只破坏未选择槽的分配、篡改独立测试副本的 meter 源均拒绝。已有 80 项记录级回归通过。未启动工厂执行、签发作业、claim/attempt、原生初始化、积分、曝光、渲染、硬件、B03 或正式验收。

**保留的失败。** build-1.stderr 是首次构建把正在按计划修改的输入源同时要求为旧 SHA 的拒绝。build-amendment 改为分别核对基线与实施字节。初版新树及已成功的两次编译/读回保留在 build-2、external、cold 等原文件中。scope-amendment 消除子件内保留父 attempts=1 和回执对父代的误指；最终验收只指向 build-final、batch-final、final-1/2。重复读取同一未消费批次应幂等；不同代的批次重放会拒绝。

**复核入口。** 在开发工作树下使用项目 Python 以 PYTHONDONTWRITEBYTECODE=1、PYTHONPATH=src:. 运行本轮 build.py，唯一参数为独立私有输出目录。再用 Python -I -B 运行 worker.py，依次传入绝对构建回执、该输出目录、publish；将输出保存为树外批次回执。最后第三参数改为该回执绝对路径即可执行隔离冷读。输出目录应位于运行树外。已有普通 prepare 默认仍返回父件；树外子件只开放准备模式，当前原生执行发行门继续拒绝。
