# G1 两动作开发测量合同

以 8714d8e0 的两份已发行八阶段协议为父，从私有单树读取槽、分配和协议原字节。plan-freeze.sha256 记录实施前登记。上轮 contracts.json 与 step-report.md 的原始失败及摘要在 plan.json。原 MOVE_ABOVE 注册时域为 1920 步，若控制器在 736 步返回，原合同继续驻留至 1920，将超出训练前缀 960 硬上限。

两次独立进程核对发行索引、每份父协议 SHA、原生八动作字段，再走 PreparedTrainingTask.compile_task 编译开发子合同。contracts.json 和 contracts-cold.json 逐字节一致。

|槽|开发测量合同 SHA256|
|---|---|
|fit-a|79daf5b5cb05a6c90b8c4fde0d1d58a3e7831fa50122be651508f7e2231c303a|
|fit-b|b714eb7b5cd62a5e6f77bcc53c94839396971272ae569ab9a1dfb6a1bae9f64f|

子合同提交父协议 SHA、分配 SHA、任务、两步完整字段、护栏与退出语义。prepare 默认仍编译八动作。显式选择须匹配该槽期望 SHA。正常 V2 builder 验证分配字节与父承诺，再把两动作交给原 worker 编译器。测试在真实 worker 编译调用前截获参数，使用明确的相机与租约夹具，两槽均比较子合同与普通八动作。签发与现场运行另需授权。

MOVE_ABOVE 沿原 recorder.execute_attempt、executor 和控制器。核对当前 PRE 获取、grounding 摘要、同一 recorder/robot/backend、原 original、有效 guard、采样器和 240 Hz 网格。guard 继续检查活租约。控制器返回即终止该时段，无额外驻留积分；同一物理步仅取一次 POST 后写专用回执。替身在绝对步 120 发令、856 返回并留证。原普通合同维持全时域；短回执仅用于本来源的 MOVE_ABOVE POST，完整时域相关证据条件仍要求原回执。

APPROACH 继承父 8000 ms 外限，V2 内部 10000 ms 保持。独立 8000 ms 单调时钟从 grounding 前开始，阶段预算与发令前开销均计入。MOVE_ABOVE 960、APPROACH 1920 物理步上限贯穿首窗；原首 15 mm 反馈后 8 步，首拒停止。第 1920 步才达到近目标的夹具在下一步预扣前拒绝。成功窗口的九行仍待逐行独立核验，不构成定位/制停/整机成功。重复绑定不能延长期限。子合同没有 GRASP。

59 项记录替身及回归检查通过，含专属合同和 builder 10 项、前轮 49 项。原拒绝、错槽摘要、PRE 更换、guard 关闭、超时和异常返回均保留。两份派生合同可复编，但已发行树未部署新源，真实作业仍受 prepare-only 门拦截。当前只绑定了现有 collection recorder 的执行 PRE。ClearanceEpisode 构造器仍自建后端、robot 和 RecordedExecutor，未证明同一现场 PRE/FEEDBACK 能进入该光学 owner。单一作业借用该 recorder 并复用同一 PRE 的现场构造、正式登记新代际及显式执行授权是后续前置。

本轮无真实作业、签名、初始化、复位、物理积分、曝光、硬件或新增预算。未使用 B03。
