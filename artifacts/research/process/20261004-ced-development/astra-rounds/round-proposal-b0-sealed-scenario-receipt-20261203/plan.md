# 密封加载实验的场景回执序列化

GPT-6.2 Astra，2026-12-03。原始失败和输入 SHA256 见 plan.json。

1. 第二轮普通进程完成前置验证及实际场景构造，在 measure_core 第246行收集回执时对 PhysicalScenarioConfig 调用不存在的方法。首两轮原件及失败入口逐件固定，未获得密封真实入口测量。

2. 仅在新私有研究入口替换唯一的 sha(scenario.model_dump_json().encode())，用专用只读回执函数取得 dataclasses.asdict(scenario)。其中 object_pose、target_region_pose 是精确的 contracts.models.Pose (Pydantic)，asdict 深拷贝后仍是模型；只对这两个具名叶核对类型并转 model_dump(mode="json")，其他叶须已经是相应 JSON 基本类型。按 sort_keys=True、allow_nan=False、separators=(",",":"), ensure_ascii=False 产生 UTF-8，取 SHA256。不得使用 default=str、任意对象方法分派或产品类 monkeypatch。

3. 保留原入口文件，在私有生成入口中检查原文件 SHA、目标函数和唯一 AST/文本节点，核对代码差仅新增回执函数和此调用；普通/密封路径用同一实现。预检以真实已构造同一 scenario 两次编码，核验全部 dataclass 字段及两个 Pose 的值，独立回读 canonical JSON，NaN须拒绝。同步验证原 XML 和场景前后无修改，记录原文件、私有入口和规范字节 SHA；原失败未产生的 scenario_sha256 不得回填。

4. 使用新私有目录，承接上轮端点守卫及五负控，回执只公开端点指纹。保留既有570件、逐次worker源校验、零网络审计、零 secret/付费/物理/任务；重新执行父计划规定普通和密封检查并独立冷读。新失败保留另立计划。
