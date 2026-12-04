# Worker B 已消费历史几何登记增补

## 原始拒绝

748d62，worker-preflight-a.stderr 在 run_live_request_loss.py:80 集合断言拒绝，尚未认领新 worker 身份。历史 refreshed_catalog 对当轮 NATIVE 自身跳过，但返回前核 984572 已在，当前 wrapper 又显式加入原件内 984580。两已包含集合条件和现场 RED 共同确定唯一缺失为 984576。四笔名义付费与双冷读已完成，bundle 834fc74647fd8df9f2f0ca61a34e275416dbdbb0a2b711c6cea14497ec9d5247。

## 原件与范围

仅改本轮 run_live_request_loss.py 的新增开发槽历史登记适配及相应隔离负控。保留旧 helper 的当轮排除、所有历史原件和旧预检失败。锁定 984576 registration 的 scene.seed、group、scene_hash、scene_xml_sha256、zero_step.state_sha256；以真实 SceneSpec、已有场景字段/编译逻辑核同组同源；zero_step.physics_step=0，登记和该次零步几何完全一致。native-timing.setup.physics_step=120、observed_geometry 与前两项逐字段一致；该观测属于实际落稳后，记录两个时点。原组 g-33e1799e5115b6005b52ea890cd22f4e。记录原始各路径及 SHA；拒绝非有限数值、未知字段或来源不一致。

## 补入与检查

保持 984572、984580 的原并入路径。新 wrapper 将 984576 的真实 seed 加入 seeds、group 加入 groups，并把登记、零步、落稳后来源映射到现有参考集合，沿用 (group,完整字段) 去重，保留三个证据来源的 provenance；如有真实几何差异须留下证据并暂停复核。每个已消费 seed、对应组、注册/应有观测几何与三类集合均需核对，禁止仅补一个整数。保留旧参考、所有独立及正式池排除、2mm 原规则，向前遍历原预注册 seed 范围，禁止预选过门种子。

## 实施准入与验收

先复核所有 SHA、新角色双冷结果和空 worker claim。仅在独立禁网新目录运行原 preflight 两进程，各自从封存原件重新加载；登记与最近参考及三 seed 的纳入凭据须完全一致。构造副本分别移除 984572、984576、984580 的 seed（3 项单独均须拒），再错组、缺少唯一几何、错 timing SHA，全部在候选认领前拒绝；不得以 assertion 削弱或固定选择新 seed 过关。保留首次失败和冷读原件。双冷通过后才按父计划独立执行后续单次真实 worker；本轮仅写计划，没有启动、重新付费、发布或分配机会。

原件 SHA256 见 plan.json。
