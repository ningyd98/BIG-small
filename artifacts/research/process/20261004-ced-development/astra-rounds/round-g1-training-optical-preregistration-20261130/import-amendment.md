# 无图形导入勘误

只读审计拒绝默认glfw版本探测时打开写管道，入口模块尚未完成导入。

d6e076be02a38fe65ab4f31160843826bf96e5e2eae50f692012fe9e37dd9a0a

仅在准备进程显式使用 MuJoCo 原支持 MUJOCO_GL=disable；保持审计原门；不调用 GLContext 或后端。

两次独立进程验证实际入口模块和正确族谱，保留首次空输出及 stderr。
