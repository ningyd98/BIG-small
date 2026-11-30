# 两个训练摆放的原发行器预登记

已用当前开发树中原发行器的纯构造函数生成 preregistration.json。该文件给出两份候选摆放、装配、完整相机及双标记几何、标定清单和实读导入来源。原 issuer 的 issue 先建立私有目录，写入库存、子分配和批次文件；worker 验证后在 reserve_attempt 写入 attempt.json，随后才进入原生操作。本轮仅调用新抽出的 construct_case，发行函数仍由原路径调用它。既有 cvfix-t01 的真实训练分配从原模板及来源字段重算后，按原序列化格式与原始文件逐字节相等，SHA256 为 439d1016bab62602ddb029af576b1695b51ead9284975b6cd06b584559bbb1ad。没有给当前摆放移植该次 run/episode。

| 训练摆放 | 种子（含 visual_seed） | 预登记工件中心 m | 偏航 rad | 监督端点 m |
|---|---:|---|---:|---|
| fit-a | 90101 | (0.447, 0, 0.035) | 0 | (0.447, 0, 0.045) |
| fit-b | 90102 | (0.442, 0.006, 0.035) | 0.026179939 | (0.4435, 0.005, 0.047) |

两者均登记 nominal 原顶视、dual 双板、装配质量 0.10126432 kg。原生重置需要同次把 visual_seed、中心、偏航和具体场景作为输入，RegisteredAssemblyBackend 另核验装配质量。表中监督端点可供核对，正式视觉目标及光学身份仍须在同一实际作业获得。

**构建与标定。** 工作树直接导入的 g1_dual_asset 绑定旧 5c8e97f5… 资产，不能用作端翼描述。准备程序在 9ed09852… 的冻结树中启动独立只读进程，真实导入其资产模块，运行原 validate_asset 和 validate_geometry。76 个来自该树的实际导入成员逐一命中 runtime-build 清单。资产 35f50ef8… 同时命中已冻结的 fit 布置和校准记录。原顶视 320×240、相机内外参、校准版 f33940579c533afe、双板 ID 7/8、面板及桌面深度图的摘要均可在交付中核对。标定限于原封闭固定场景；它不提供本次实物在场或光学许可。

当前工作树另实际导入 issuer、更新后的训练入口、参考修正、记录类和 MuJoCo 控制模块，将实际路径/SHA 对照冻结构建清单。两组来源并存，并无可以统称的已发行运行代际。原 g1_complete_build.prepare 从父代复制并按指定脚本/配置覆盖；它的输出目录是正式的私有 builds，且训练入口不在其既定覆盖清单中。本轮保留 deployable_generation=null。默认 GLFW 探测的首次导入拒绝已封存，采用库支持的禁用图形后端设置完成导入。

**发行边界。** 原私有登记与 worker 均核验 ordered slots；当前 fit 摆放尚未被该所有者收入其实际可消费登记。预览只输出所需字段，省略在线 issuer 所需的正式 case/batch、attempts、catalog 和运行目录；allocation、claim、reset_receipt、exposure 均为 null。准备进程对 Python 写文件/建目录/改名操作安装拒绝钩子。没有执行 build.prepare、register、issue、reserve、reset、相机或技能。角色、构建与相机错配三个负控均拒绝。

**同一所有者的下一个接口。** 所有者需要封装包含正确端翼覆盖、当前执行器与训练修正的同一冻结运行树，注册这两个训练摆放和同步保护，在真实分配获取前核对本轮摘要。原 run_registered_approach 的开发版本仍拒绝原生 backend。若以后有合格的分配与运行权限，原生 RESET 收据、实际 episode/场景、当次双指及编码器、原标记图像与曝光时钟、PRE/FEEDBACK 净空和执行边界保护只能由该次作业提供。本次交付未消费运行。

复核可从工作树根目录运行项目虚拟环境的 Python，设置 PYTHONPATH=.:src、OPENBLAS_NUM_THREADS=1，并以 -B 执行本目录 prepare.py。两独立进程的 stdout 逐字节相等，SHA256 为 8b5354376ec12498f6ef293012f3bb84303786ad07468604697b4a732e64cc5e。
