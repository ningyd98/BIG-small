# R413 无渲染诊断的运行目录复验

计划模型 `gpt-6.2-astra`，2026-11-30。目标节点 `tests/test_guarded_execution_v1.py::test_actual_mujoco_guarded_diagnostic_no_render`。基线原始行、固定输入 SHA256、工作提交及 R437 成功调用的原件路径见 plan.json。

运行环境缺少 R413_STAGE_DIR；测试在进入诊断之前直接索引环境变量。当前基线进度记录只显示 FAILED，最终按 traceback 复核。同一环境补齐变量后取得本轮诊断才可关闭该节点。

当前仓库 .venv、MuJoCo 与源文件及场景可读，磁盘至少 1 GiB 可用，允许约 11 秒实际时钟诊断；创建全新 0700 非符号链接私有目录，actual-diagnostic 子目录必须尚不存在。

1. 核对 HEAD、固定文件 SHA256、基线该行及历史 R437 同节点的 1 passed 日志，仅对新证据写入。

2. 沿用基线同一宿主权限、仓库 cwd、解释器及仿真环境，唯一新增功能环境变量为 R413_STAGE_DIR=<新鲜私有目录>。单独执行 .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_guarded_execution_v1.py::test_actual_mujoco_guarded_diagnostic_no_render --junitxml=<独立结果路径>；保存返回码和两路日志。

3. 独立读取新 actual-diagnostic/result.json、operations.json、preregistration.json。核对 status=PASS、physics_steps=2、两个 PHYSICS/END、无 CAPTURE、三项预期拒绝顺序、无主或次错误、qualification=UNKNOWN、full_horizon_producer=UNAVAILABLE。记录文件 SHA256 与实际状态；残余失败进入下一轮。

4. 单列基线最终失败与复验结论，生成步骤报告并并入阶段总结。保持源代码、现行基线和历史冻结原件。

## 其他历史环境输入

BIGSMALL_R158_LEGACY_GOLDENS 与 BIGSMALL_R158_COMMAND 由 legacy golden 用例直接读取；green 必须提供匹配的既有 golden，具体用例可接受 t1_green 或 final_new23。T2 收尾要求 BIGSMALL_R158_T2_RESOURCE_DIR；T3 另直接读取 BIGSMALL_R158_COMMAND。R175 的 BIGSMALL_R175_RESOURCE_DIR 通过可选分支使用。

R223 的两个必填输出目录已经单独建轮。

R489_TEST_PROFILE 由用例传给自己的子进程。

仅记录当前两步无渲染 MuJoCo 诊断。其余历史变量按对应失败节点另行立项；不可为全套统一设置历史阶段名、覆盖 golden 或推定正式研究资格。
