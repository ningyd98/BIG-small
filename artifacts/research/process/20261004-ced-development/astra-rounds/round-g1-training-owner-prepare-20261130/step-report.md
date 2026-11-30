# G1 训练作业所有者零动作预检

两份训练登记均能从摆放中心和预登记偏差重算 APPROACH 终点，且与入口注册表和历史动作一致。**两份作业均不能取得真实动作准入。首个缺件是把 fit-a/b 的场景、训练角色、装配、标定和当前控制构建绑定在一起的同作业光学分配。** 原始预登记提交给真实 bind_allocation，返回 incomplete verified optical allocation。原档只有校准摆放的角色和端点，不含该光学凭据。

| 摆放 | 种子 | 工件中心 m / 偏航 | 端点 m | 原 APPROACH 时钟 | 反馈次数 |
|---|---:|---|---|---|---:|
| fit-a | 90101 | (0.447, 0, 0.035) / 0° | (0.447, 0, 0.045) | 856–1432 | 73 |
| fit-b | 90102 | (0.442, 0.006, 0.035) / 1.5° | (0.4435, 0.005, 0.047) | 864–1432 | 72 |

历史 init 以普通 MuJoCoPhysicsBackend 在 S01_NORMAL_STATIC 开始。训练动作收到固定 bench 端点，VisualServoSession(lambda prev:prev) 返回原值；逐步观察器用于收集物理标签。73/72 的分母是监督目标回调。初版合成成功只覆盖调度。原代 9ed09852… 的资产与当前相同；与清单核对的 backend、skill_robot、visual_servo 及完整 CV worker 四个模块全文均有变化。逐项历史及当前 SHA 在 first.json，查验范围是这五个成员。

**正常视觉来源。** ClearanceEpisode 继承 TranslatedEpisode、GuardedClockEpisode 和 dynamic_vision.Episode；正常执行先走 PRE admission，在同一 episode 构造参考帧和 OpenCVServoFeedback。每次 FEEDBACK 重新 capture，provider.update 后走 Shield 与 check_current，按允许且未修改的判定继续。check_current 需要实读分配字节、已独立验证的 RESET 身份、构建与标定摘要、nominal 的精确 RegisteredAssemblyBackend 类型，逐帧还需 frame_id/校验和、对时的 RGB-D/关节及双指位置速度、TCP 和相机姿态、当前控制交接。完整 LocalClearance 返回非 CLEAR 时首拒。APPROACH 的短程/制停包络属于此处的门。PRE 和每次 FEEDBACK 的资格不能延长到任意物理子步。

**正常同步来源。** NativeCollectionApplication.run_from_worker 在自身 live backend 的 reset 和 recorder 登记后安装 _collection_guard 和退出制停范围，然后进入按步 capture。_guard 检查真实 worker origin、库中 job、租约/期限、当前连接、急停与碰撞，并记录执行边界。其权限依附该作业的后端、recorder 与生命周期。它不提供上段光学净空证书；历史 fit bench 没有这一绑定，仅有 callable 或函数名无法发行权限。

**既有来源实证。** 已明确登记训练的 cvfix-t01 / train-approach-probe-02 是独立正控。核对父分配到子分配的 SHA、原始 RESET BEGIN/END 同操作及零时钟、标定清单、生成清单和原资产后，当前纯光学绑定函数接受了真实来源，返回 case cvfix-t01。此为历史材料的当前绑定复核。该作业种子 251125901、070531c7… 构建及场景均不同；把同一分配换成 fit 场景或历史 fit 构建即被原绑定函数拒绝。其成功也不证明该历史作业安装了当前同步执行保护。

**接入边界。** run_registered_approach 所需 role、case、固定端点已落实；backend、同次 episode_id、原 session、caller-owned trace 的实际派发参数保持空，预检不发行运行。若将来由授权同一所有者持有这些材料，还须解决两个接口约束：正常视觉回调归属于 execute 里的闭包并经过 RecordedExecutor，直接替换执行器会丢失调度身份/时钟；训练名义参考要求视觉返回的终点逐次严格等于初始终点，而原光学回调返回实测修正值。当前来源不能证明修正恒为零。不能截断修正、冒用另一次 reset 或以固定返回值通过。

**复核命令。** 从开发工作树根目录以 python3 -B 执行本目录 prepare.py，可附 --case fit-a 或 --case fit-b。预检完成返回 0；--require-dispatch 在当前条件返回 3，输入损坏会报错。两次独立进程输出逐字节一致，SHA256 为 e943dcac0865c86cc58dfd3bc850e57489102a6cbcac874c0ec0646b21878690。五个拒绝对照包括错误角色、篡改摘要、异场景、异构建和将 bench 登记冒充光学分配。全过程无新分配、复位、曝光、积分或硬件调用。
