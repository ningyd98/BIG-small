# plan

baseline — aadeb605979d1ea047a10a03d5ae5826f5dadb4f

problem — 历史普通 APPROACH 的移动视觉目标首拒 target jump，既有名义参考只在离线求解器。

hypothesis — 固定视觉终点和受限关节参考可共用正常闭环。

scope — 训练专用调用入口；正常技能及视觉循环仅添加默认无效扩展点。保留历史首拒。

preconditions — 仅 fit-a/b 已登记训练目标、同刻 HOLD、原模型、5/8/240Hz 时钟及有效正常观察/安全回调；失败不得发运动命令。

method — 逐轨记录双替身的逐步状态、每五步发令、每八步采样、终点稳定和超时；身份、起点、时钟、反馈和逐步保护拒绝为预期负控。

boundary — 合成响应只验证调度及收尾；真实跟踪、开度、接触和完整安全均未知。无复位、曝光、积分、硬件或正式试次。

inputs — {'artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-bounded-training-handoff-20261130/trajectory.py': '5e44b1ced5423c4b35c1d81314e69d02db0d86b0477ca93043c328c21ba58fda', 'artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-bounded-training-handoff-20261130/cold-1.json': 'da0468dfeeed9be363b573d1027700c4aab96ec976cbb345d59e199215f999f1', 'artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-bounded-training-handoff-20261130/plan.json': '6f06c21ccf272bf14f730f20600cb72342d614b5b147b25e569920872a183c0e', 'src/cloud_edge_robot_arm/simulation/mujoco/visual_servo.py': '71218ee666b8b90772cc9e3a03bab93c45c57d3ae6017c8ec734e9dd3fb13ff8', 'src/cloud_edge_robot_arm/simulation/mujoco/skill_robot.py': 'fb2b5179d76cdc438c67f6447e450b495eba569bfbfefad4d38bb299ff82820c', 'src/cloud_edge_robot_arm/simulation/mujoco/backend.py': '120869db03b009b919c550c01d2b9803e9203523148484d24bb99403edf0e843', 'artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-approach-entry-reference-20261130/readback.json': '2842c6e82f569f940cae51fd2659f20d42d449a1bc224a06169a33957566ae89', 'experiments/results/g1-skill-handoff-20261125/physical-capture-01/fit-a/summary.json': '93e9caee6621b8185710525a13e86c920da8c01ef159ce973df1b3471ca81586', 'experiments/results/g1-skill-handoff-20261125/physical-capture-01/fit-a/commands.json': '1b349f17ccfa4c0da6f819b25104b7d10aa0d48925af403a6ae16604c3845da3', 'experiments/results/g1-skill-handoff-20261125/physical-capture-01/fit-a/actions.json': 'f92b24cff0a049fd423a6ba20957406579fabb78e8b07a06da5ffebd294bd36b', 'experiments/results/g1-skill-handoff-20261125/physical-capture-01/fit-b/summary.json': 'b1bcd4c2437eb1f41f6edc98b11c076afa79e5f01c43dc43cfe0be2d4c1e214a', 'experiments/results/g1-skill-handoff-20261125/physical-capture-01/fit-b/commands.json': '25a02b203ad3722c1d4c38b16b954b49f2ec3913f893e0941683fd8f5e3af332', 'experiments/results/g1-skill-handoff-20261125/physical-capture-01/fit-b/actions.json': '08791012faf30cf3a800b67b8ba096c98fe838f1bb5f91f87513d7492755cf55', 'assets/robots/franka_panda/scene_g1_development_dual_id7_minusx130_id8_plusx130_end_wings_v1.xml': '35f50ef8d18a13828541226552678b8ac3fcff4d597794957332f65eb623e1b6'}
