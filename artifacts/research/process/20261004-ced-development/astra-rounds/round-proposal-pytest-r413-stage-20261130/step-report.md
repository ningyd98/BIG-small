# R413 两步无渲染 MuJoCo 复验结果

`tests/test_guarded_execution_v1.py::test_actual_mujoco_guarded_diagnostic_no_render` 在宿主返回 0，pytest 记录 1 passed in 10.42s，JUnit 有且仅有该用例。全量基线中的原始失败行及其 SHA256 已保留。

在 0700 的空 stage 目录下新增 R413_STAGE_DIR，沿用宿主全量测试的软件 EGL、四线程和禁用实际运动、付费调用的环境。实现时 HEAD 为 `64596ae75cdbd1dcd851ff246853caa2f7053cf9`；计划中的固定文件仍逐项匹配，诊断注册时钉住的源文件和场景散列亦已核对。

独立读取注册、操作流和结果。注册与输出的 assignment 相同；两次 PHYSICS/END，零 CAPTURE，依次拒绝 expired_command、expired_step、closed_step。主错误为空，次错误和观察器错误均为零。诊断返回 PASS；qualification 为 UNKNOWN，native_authority 和 full_horizon_producer 为 UNAVAILABLE。

原始命令、退出码、JUnit、诊断 JSON 和双路日志保存在 `cache/research/proposal-all-tests-sol62-20261130/r413-guarded-replay-01`。本轮核对了 1 个节点；验证清单含每个原始文件的 SHA256。
