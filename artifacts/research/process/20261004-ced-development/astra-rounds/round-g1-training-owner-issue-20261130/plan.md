# 非消费训练发行及 worker 移交

f14f6a836708bc5f9c1748f4c7ca9f53a0f59814

登记库已存在，目前没有按该库发行真实训练子分配或供 worker 按批次检查的入口。

主机管理CLI、专用训练发行器与worker零动作移交口；只写统一训练私有根中唯一训练批次；锁定两槽、不覆盖旧件。

从read_registered_slot独立读取两个有序槽；经原construct_case生成绑定清单、执行器/保护/视觉来源及校准的子件，摘要绑定发布整批。临时兄弟目录加原子无覆盖目录改名，无reserve。worker按真实批/子摘要与原槽重建比对，输出可交给同一runtime的原始分配字节与路径。

首发并行真实发行，重试核对 inode；两个独立读回；错误角色、槽、来源、校准、代际和冲突拒绝（变异仅在隔离夹具）。

不启动原 worker/run/EGL/RESET/step/capture；源文件存在与现场同步保护及准入分开；只可到下一消费者入口。

{'scripts/graduation/g1_complete_trials.py': '49b5de7e1d0938b17e2b5ec0fb0adc74c0485b0676a269d9800b943f302c81f1', 'scripts/graduation/g1_complete_worker.py': 'b1c73e16cceae628102db09d4d1f1b50581009dfd774422903dd902badb51955', 'scripts/graduation/g1_training_owner_registry.py': '1fc6f6c6f2089077655a5560811ac13c6a6b480de68454e077baed6fe5d0ce66', 'experiments/results/g1-training-unified-runtime-20261130/registration.json': '24425de1f1f30dad1a3a010dee834c35959c936fe651c057c7609004e6ab6fe8', 'artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-training-unified-runtime-20261130/runtime-inventory.json': '4a1576203e6082968d4e5e140df3996e41235c84e1276a545017e96fff971065', 'artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-training-owner-registration-20261130/cold-1.json': '41ae8acf1cdd2d7d6faedffa3ae4aa7864ac783d485206549406432a202714df'}
