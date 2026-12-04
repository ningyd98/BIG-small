# Workbench 受保护发令与稳定放置准入

## 实际起点

5e4f26c7 的 2026120522 是已消费的单笔 capture-only 开发作业。TAKEN 后真实再采一帧。两独立冷读须以双方实际终态核验，原票、原租约及原作业永久保留原范围。G4 旧 S01/31 两臂各七项技能、5379 连续物理样本、完全入区稳定 2.1625 秒，复用其独立放置评分和 SafetyShield 行为作回归。两臂没有为本 Workbench 的角色、合同或校准发布授权。

## 先取得可接受的原始图

逐项比较同一终步的 physics.post_state_payload 与 envelope.terminal_state_payload、首次分歧字段及生成操作、采样时序。raw_episode_v3.py:1112 对完整 payload 散列。新开发作业检验零后续步及保护操作在同一步的顺序；保留真实前后状态，并在生产写入端明确终点语义，独立验收完整 RAW 图；禁止回填原件、删字段或宽松比较。坏图排除于校准，身份研究可并行。

## 固定带标记资产和任务

当前 v3 登记 ID7/45mm、color_v2 指纹，admission_scope DEVELOPMENT_ONLY。S01 默认 scene.xml 来自另一几何。raw_recorder_v3._current_asset_hash 优先实际 MjSpec XML 摘要，否则读取 backend._config.model_path 并排除符号链接。execution.py 还以真实 model_path 比对抓取 profile；task_semantics 另记默认资产。先在公开 Workbench 入队前验证 manifest→实际模型→reset/raw→设备角色→marker/抓取/相机配置一致；同名替换、未登记变体、错误相机、标记附在干扰物都拒绝。若无法正规选择，单列最小受管资产选择修改与同代角色重验。不要用历史 side_y_plus 快照或改 YAML scope 授权。

## 独立新帧识别

仅凭真实新票、新帧 RGB-D、顶视标定及当前登记可见标记，重算目标、区域、局部支撑、抓取几何和唯一关联。持出错票/过期/重复标记/异物/遮挡/无深度应拒；oracle 仅在独立离线评分。先独立双冷核验实际当前作业。

## 建立校准来源

当前 release runtime 缺 configs/research/native_calibration_sources.json。from_application 要求设备源散列内同一索引、登记 registry、独立 APP_OWNED_RAW_V3_CALIBRATION catalog 和 reconstruct_registered_calibration 成功。R468/R470 已消费失败、v10 前缀和 G4 成功均不可重签。先注册新的开发采集/独立传输配方和资产/相机/动作/时域范围，由应用拥有真实原件及发布器；先验证一个完整可冷读组，再按独立组连接规则达到固定 0.9 conformal 排名所需至少9个有效独立组件。重复 seed/图、缺失动作、未来窗截断、错 camera/role、dev marker 冒充受信输入必须拒。若采集依赖尚未批准的教师运行，先申请独立配方，严禁用待估界为采集本身授权。

## 两种界与发令

native_geometry_calibration 独立重建同观测同原标题动作的几何误差米界；motion_residuals 从真实连续物理、登记点及对应动作未来整窗形成速度残差米/秒，逐一核查支持域、时长、单位、独立组和有限值。核 from_application.estimate 对本租约/原动作/grounding/reference/当前时间的正负控。native_action_contract 现无几何及运动界；单列产品接线把两种经过源校验的结果送入原门，任一 UNKNOWN 都停止。以错合同、跨组拼接、过期5秒、撤租、不同资产、错点及缺一界作 RED。保留原控制/硬停/监督/预算/签发。

## 实际新槽与最终放置

先拒网公有 Workbench 走单一 MOVE_ABOVE 的完整入队、当前帧、校准、独立派发与硬停止边界。未完成动作范围审核仅可观察真实拒绝；正例须单独登记动作许可和隔离仿真，无实体。10秒只适用 PLAN，动作证据原5秒。之后另一授权作业使用八步原合同，每步重新校验全部前后条件、唯一发令、抓持、放置、释放和撤离。以实际连续轨迹、区内完整物块、释放后稳定达到原 evaluator 阈值、保护日志与两份独立冷读验收。单步通过不证明放置，正式 G0/G1/B0/G3 仍需原准入和分母。此计划运行/云预算均零。

逐文件 SHA256 见同目录 plan.json。
