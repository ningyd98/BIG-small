# 统一训练运行树

最终本地代际为 `4a1576203e6082968d4e5e140df3996e41235c84e1276a545017e96fff971065`。私有运行树位于工作树下的 `experiments/results/g1-training-unified-runtime-20261130/builds/<代际>/runtime-source`，已验证被 Git 忽略。公开 runtime-inventory.json 与该树中 runtime-build.json 字节相同。清单含 2065 项。两次从源重建均先在不同临时目录组装完整树并经原 check_tree 严格全树校验，产生相同代际，再校验已存在的发布副本。较早的 2064 项开发代留在私有目录，最终代另含训练 HOLD 来源及新增的核验内容。

**实际组成。** 以原 9ed09852… 的 591 文件树为底，保留已覆盖的端翼 rig、场景绑定和动态视觉路径，叠加当前保护应用及其模块、完整 CV worker、净空/视觉模块、控制器、纯训练构造函数、V2 入口、轨迹发生器和记录类。使用原构建的 print_registration_sources 处理标记内核。训练轨迹求解用的 SciPy 1.17.0 及其自带共享库在树内，原校准图、深度图、清单及训练预登记亦在树内；没有把私有原始图或运行树列入提交范围。Python、NumPy、MuJoCo、OpenCV 等基础运行环境依赖本机项目虚拟环境和系统库，当前交付不构成跨平台自包含环境。

**隔离复核。** 独立进程使用 -I -S -B，禁用 .pth、可编辑导入和用户环境路径；只显式加入该运行树及项目虚拟环境的依赖目录，关闭图形上下文。对所有实际加载的项目包和 SciPy 模块验证来源，关键模块同时比对 __file__ 和清单摘要。尝试从外层开发树直接读取或动态导入 rig 源均被拒绝。向原 check_tree 提交一个篡改资产摘要的内存清单也被拒绝。真正导入的 rig 仍为 35f50ef8… 端翼资产；原 validate_asset/validate_geometry 通过，与 fit 预登记、320×240 顶视、双标记和 c0369782… 校准清单一致。原校准深度图逐一复核。

**实际入口与限界。** 在同一树从原纯构造函数得到两个训练预览；分别用原训练 APPROACH 同刻 HOLD 和端点经原 FK/IK 编译出 405 和 401 个关节命令节点，时长 8.4167/8.3333 秒，连续速度与加速度界合格。没有派发这些节点。独立进程调用 V2 的真实入口并验证收到未注册物理派发首拒；无真实注册时，原光学类同样以缺少认证的独占开发环境拒绝。没有赋予任何合成 RESET 或曝光身份。两次读回字节一致，摘要为 `3b5d2546a32184f20c3a4f1e26d75d99153763337717f0f8242a6ef9d2628954`。零分配、claim、复位、曝光、积分、硬件或外部请求。

复核可在工作树根用项目虚拟环境 Python、PYTHONPATH=.:src、OPENBLAS_NUM_THREADS=1 和 -B 执行本目录 build.py；随后以生成树为当前目录，用同一 Python 的 -I -S -B 执行树内相同相对路径的 probe.py。实际命令与稳定结果对应 build-final.json、build-reproduced.json、final-probe-1/2.json。原 check_tree 验证内容完整性；本轮 schema 为 g1.training.prepare-only-runtime.v1，原正式发行器的注册身份、同一所有者同步许可、现场 PRE/FEEDBACK 与原生尝试仍未取得。
