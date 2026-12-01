# G4 付费开关的零调用核对

首次启动在读取活动 GPT‑6.2 Sol 配置后由原付费门拒绝，未初始化相机和后端，未发送任何 HTTP 请求。原退出码和失败日志保留。

在相同主机和同一冻结快照上，分别解析缺付费进程变量及只设置该变量的配置。前者原样拒绝，后者可取得当前已授权的官方模型，快照、路由及 low/4096 参数相同。配置对照的 API 调用次数为零。随后仅在新运行命令开启该变量执行原批准的两臂，两条真实请求均已写入台账终态并完成读回。

[配置对照](paid-environment.public.json) · [初次启动失败](evidence/first-startup-error.txt.gz) · [两臂原始读回](../round-proposal-g4-paired-development-20261201/independent.json)
