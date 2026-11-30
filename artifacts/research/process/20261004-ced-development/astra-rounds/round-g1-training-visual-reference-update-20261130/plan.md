# 训练参考视觉修正

da7fcf0277aee5bac73e1505239b5d4ffea8cde5

非零视觉端点改变量在原训练参考触发 Cartesian reference endpoint changed。

可用原终点FK/J求解新终点关节，保留当前已发命令/速度并用五次平滑权重延展当前剩余参考；整条派发网格限值合格后发布。

新训练入口版本、原视觉循环默认拒绝的显式虚方法；保存原轮所有字节。

修改前在原入口第8步注入+1mm x 并封存实测软件首拒；零修正对照两摆放、早期及连续反馈修正、错时、10mm越界、过晚剩余窗口不可实现、耗时超100ms；从真实替身命令账本独立核验改变/限值/终点、首拒无后继运动命令。

仅记录后端、同刻作业/步/时间/命令序号及可信测量来源；控制器原门原期限；需同作业真实准入的前置仍缺。

合成运动学开发验收；不得签发真实准入、积分、复位、曝光或配额。

{'artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-training-approach-dispatch-20261130/training_entry.py': 'dc200941fd449f67ccc62791db664f5a8a8457b32f5eceb5469a413651a6f724', 'artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-training-approach-dispatch-20261130/training_trace.py': '6ab025c3a0d94652e74b82d8f593a733347ea5e4d16b2bb54cb0fe3bf3837fd6', 'artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-training-approach-dispatch-20261130/verify.py': '2510f38f527c230f6e819a6634d1b16c37a549920d248e083e34db22ab4d9766', 'artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-training-approach-dispatch-20261130/trace-amendment/verified-1.json': '1dfecb6e6f25dfff0013ede465011cfe586fcc63705c1da6493afcc08758dab3', 'artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-bounded-training-handoff-20261130/trajectory.py': '5e44b1ced5423c4b35c1d81314e69d02db0d86b0477ca93043c328c21ba58fda', 'src/cloud_edge_robot_arm/simulation/mujoco/visual_servo.py': 'c101633091789b179170480f3d1c8bd3c3662d1758d4653cf6b606a201098f40', 'assets/robots/franka_panda/scene_g1_development_dual_id7_minusx130_id8_plusx130_end_wings_v1.xml': '35f50ef8d18a13828541226552678b8ac3fcff4d597794957332f65eb623e1b6', 'experiments/results/g1-skill-handoff-20261125/physical-capture-01/fit-a/actions.json': 'f92b24cff0a049fd423a6ba20957406579fabb78e8b07a06da5ffebd294bd36b', 'experiments/results/g1-skill-handoff-20261125/physical-capture-01/fit-a/commands.json': '1b349f17ccfa4c0da6f819b25104b7d10aa0d48925af403a6ae16604c3845da3', 'experiments/results/g1-skill-handoff-20261125/physical-capture-01/fit-b/actions.json': '08791012faf30cf3a800b67b8ba096c98fe838f1bb5f91f87513d7492755cf55', 'experiments/results/g1-skill-handoff-20261125/physical-capture-01/fit-b/commands.json': '25a02b203ad3722c1d4c38b16b954b49f2ec3913f893e0941683fd8f5e3af332'}
