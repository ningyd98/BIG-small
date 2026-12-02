# B0 精确 float 复制候选的原生八步开发复测

作者 GPT-6.2 Astra。

1. 问题与输入。基线 93f8d3d0085fb74006b37e5058e1c47a4e22be4a；当前根 426 项 src 清单与已验证软件基线全部相同，419 项为 Python 源。当前工作树另有用户 AGENTS.md 和两个历史工作树状态变化，不纳入试验。软件候选仅 backend.py 的精确内建 float 早返，基线 498efa2b2947d70cce8e311aa57a77fbcb50a978db592f44cba8d0ac2f5aa7e0，候选 f82a389d72842d35d3350d229076e766310cefe4436023a43564759a3ee23f53；软件两帧四组 38.163–39.227 ms 净省。旧 984568 原生 493.703864 ms，末次 CAPTURE END 80.407336 ms。此次独立新场景不能通过减去软件结果预测实时性。

2. 限定实施。新建等深私有 A/B 开发树，导出固定 HEAD 的 src、scripts、tests、所需 assets/config、批准的开发计划与工具及实际运行依赖；两侧同数目录层级，不得通过指向产品树的链接带入不透明源码。只在 B 应用冻结 patch，独立重新散列；与前次只含 src 的 426 项树交叉核对，新增脚本、资产等另列摘要。运行环境使用同宿主 .venv 的绝对 Python -I -B 和显式批准树的 src/root，工作目录为该树。分别报每个真实导入的工程模块 __file__、候选来源、角色和 worker root；断言运行中的 backend 是 B 文件。原件以单独绝对只读路径提供，所有新 DB/raw/日志创建在 B 的全新输出。若绝对导入、脚本路径、权限或资产不能满足原门，应记录并仅交隔离候选。不可静默导入根工作区 backend 或从旧私库重用 runtime 对象。

3. 软件门。先重验旧 A/B 软件证据、Ruff、实际端点的字节及错误/混合对象/别名对照。对 A、B 两侧固定同一 pytest ID 集合、当前等深新树来源与无云开关，运行本计划冻结的八份 recorder、guard、reset/capture、pilot/owner/runtime 模块；明示跳过与理由、覆盖与耗时较长的渲染项须拿同一互斥锁，不并开 GUI。两份树的业务判据必须一致。禁止用 pytest 绿替代角色或原生门。记录真实 worker 53 项静态复算与两份名义证据冷读；原名义角色 cloud 15、edge 5、device 13 项均与现根一致、均不含 backend.py。PILOT_WORKER_SOURCE_PATHS 经 RECORDER_SOURCE_PATHS 纳入 backend.py。用原 PilotWorkerAttempt._enter_attempt 从 B 的 RoleRuntimeBinding.root 独立构造三角色及 worker 路径并集并执行实际 pin_worker_source_inventory；新运行的 53 项逐文件哈希必须与真实 B 路径一致；backend 行指定 B SHA，A 为旧 SHA。禁止给旧名义报告补签、硬编码旧 worker 53 项或改 H5。B 的实际云/边/端角色证据冲突或缺失则停止。

4. 场景登记。以 984568 的 reprofile_native_wait.candidate_sources、previous.registered_sources、compiled_geometry、episode_boundary 和原 4827 记录为起点，新增 984568 自身的实测 geometry 和 group；合并截止登记时所有已消费 B0、G4（含 0001–0011）、其它重叠开发重置与轮次中并行新增场景，既有项用组/scene hash及实测几何区分，不按试次名重复计。对 G4 0011 独立绑定原池 execution-plan.row.scene、reset raw 物理观测和两次冷读，seed 2026100507、group g-579ba1c7e10f84458b786c439c98949a。既已纳入原池者保留实际消费与实测 reset 引用，禁止把末态位置冒充初始几何。重新报告总数、来源、去重明细；不得继续硬写旧 4827。登记从 984569 升序取首个未消费 seed+组且对每个参考物理变元满足原最大轴差严格 >2 mm 的合格场景，不预报实际 seed。固定候选区间为 984569…994568（含），耗尽或遇不能解析的必需新来源时停。输入登记后到原生启动前锁内复核，实际单次 reset 后再次核编译 XML、目标/目标区几何、最近参考和轴差。

5. 宿主前置与互斥。同一软件 EGL/原 CPU 亲和/计时条件（核对原 pinned CPU 当前可用），真实顶部 RGB-D 与原 OpenCV 设备栈、原分辨率和 raw recorder，沿用真实模型配置名义证据但不调用模型。核查显存/系统内存和可写磁盘、宿主原 venv 导入与软件 GL_RENDERER，不能仅检查两个环境变量。先拿合作项目单渲染器锁并核活跃图形/负载，全部 EGL 类测试/原生工作与其它 G4/G1/B0 串行；不能抢占既有进程。禁外部网络、全部 planner 请求和凭据，保留 forbid_network/forbid_planner；原控制器安全、任务120s、外部看门狗60s依原开发工具，B0 周期5s、本地帧5s、云回复10s、正常 TTL/租约、身份与原 H5 全数保留。若尚无新鲜合格 nominal 来源，公开区分已有角色探针与正式执行授权，不能借软件诊断补足。

6. 一次真实 B 窗口。以 reprofile_native_wait.py → run_wait_profile.diagnose_episode → previous.run / pilot_worker.run_pilot_visual_worker 为模板，在开发轮次仅传入新的冻结路径、登记、来源树和私有输出适配。旧脚本 check_pins/verify_software 使用历史根与已变多轮的输入；按目的保留原件完整性的历史核验，精确另立 B 的新运行清单及逐项差异，不绕过原实际 worker 入口、角色/来源/租约校验。120 步原姿态落稳，合法当前 PLAN claim 120→128，只准一次原 _advance_wait_steps(8)，零任务动作/运动或夹爪命令、零故障、零 HTTP。保留真实 passive CONTROL 事件，不因零运动命令删控制。保存 ops/原始帧/样本、租约、当前源码清单、整批时标、CPU/墙钟、PNG、SQLite/purpose、worker 源和退出码及业务状态。检查 H5/所有历史原件运行前后摘要。未达到准备条件不得以 bypass 或裸 backend.step 代替。

7. 冷读与判定。用一次新场景的实际产物、两个独立冷读，复用 native-monitor reader 的 ID/嵌套和 BEGIN/END 语义；开发适配器按实际 episode、group、step 标记、acquisition 与 owner 栈求唯一匹配，禁止把旧 80ms 下界或固定旧组/旧源 SHA 当成新结果的断言。检查 8 个连续样本、32+2 通知若与原固定 capture 相位吻合、相机身份和哈希、归属及无旁线程漏计，窗口成功与业务 worker 终态分别报告。测整批 owner wall 及含安装的外包墙钟；登记的整批原入口 8/240=33.333333 ms 是唯一 1:1 单批时限。按逐项独占重算 CAPTURE END CPU/墙钟、physics_control、raw、RGB-D、角色来源、lease/WAIT、SQLite、other_guard及未分类，报告原生历史与新值和最大项（984568 是角色源145.251ms、其余活动检查115.462ms、租约归属114.271ms）。不给重叠区间重复加总，也不能把独立场景差归因成配对因果效应。

8. 作用域与采纳。若合法新原生样本的 CAPTURE END 对应软件改动、耗时与方向一致且 byte/shape/错误/隔离、来源、guard、任务边界、真实相机工件均过门，则可报告候选获得原生路径验证，保留场景差异；任一证据缺失或恶化，保留隔离候选及失败。本轮不直接合并产品。未来产品采纳需单独计划、在目标产品版本重新跑完整影响面、源链接与 nominal/workers 如实更新且正式协议批准，不能修改冻结 H5。即使单批通过也只有单次开发原生门，不能替代旧完整多批吞吐、真实时效/名义 B0 准入。若 >33.333ms，明确“本次未达到实时门、正式 B0 零新增”，继续报告原生候选效果及最大剩余守卫；不得付费重试、扩大步数或调 TTL。发生新根因/意外故障立即存证并按 AGENTS.md 再规划。

输入 SHA256 见同目录 plan.json。
