# B03 Q 的首次正常入口试次止于来源校验

B03 Q 专属开发槽执行一次。原 owner 在独占 NVIDIA RTX 4070 Ti SUPER 上完成一次真实 reset 与 120 步沉降；原件含 121 个逐步物理状态、5 次相机请求和 3 张保存的角色图。第 0 步初始工件中心为 (0.4462, 0.00855, 0.035) m，偏航 −1.49°。第 120 步 BOOTSTRAP 的登记交接前，本地净空证书初始化按来源 SHA 拒绝。八个意图均保持 NOT_RUN。停止在同一步留下 hold_current_joints 和 emergency_stop，安全停止成功，没有再积分；原 SQLite 作业以失败释放租约。GRASP/POST 和首八步均未观测，静态成功率无新增正式样本。

原入口按单独登记验证新代和私有槽：父代为正常 preflight-05，真实执行保留此前正常 worker 和原控制器，解除旧 preflight 的首派发前诊断截止，另加 B03 的前缀限额及当前工作树载物观察器。三张原图片分别为 reset、bootstrap、terminal。动作分派为零。早期台架中的 B03 成功抓持并未计入这次复位。[原件读回及完整调用栈](result.public.json) · [开发登记](registration.public.json)

## 失败根因与零步复核

正常来源加载器 frozen_red_geometry 要求 runtime-source 的直接父目录名等于 runtime-build.json 的完整 SHA。首版构建器将同一份有效清单放在以研究名称命名的目录；分配加载和代码目录 620 项 SHA 校验均通过，原生正常路径首次构造 LocalClearance 才触发路径与摘要不匹配。该拒绝发生在首次光学净空判定前，不能据此评价 B03 抓持、通行能力或反馈时限。

将同一代 620 项来源及其清单复制到独立 builds/376db00c3bb4842b7536bc4c6c060f753206b69cec5aef7d9c446cc76a537ad6/runtime-source 下。在新的纯 CPU 进程里，从本次实际 reset、封存 allocation 和标定重建该代身份，调用同一 LocalClearance 构造及关闭。来源加载成功，红墨几何库按原摘要装入，机器人参考渲染器未初始化。旧父目录和错误摘要两个负控均维持拒绝。修复证据限构造器，未实测后续图像资格或反馈。唯一试次已用完，追加 reset、曝光、积分、正式、独立评分及硬件均为零。[勘误计划](bootstrap-layout-repair/plan.md) · [零步预检](bootstrap-layout-repair/preflight.json)

私有原件位于 experiments/results/g1-b03-q-normal-prefix-20261130/batch/b03-q/instance。公开读回逐项核对了分配、claim、源、三张图的文件与帧身份、时间序列、真实动作回执、首拒与停止结果。
