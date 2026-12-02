# G4 测力读回器列表推导换行

GPT-6.2 Astra · 2026-12-02。原始行、源码和原件散列、Ruff文本见 [plan.json](plan.json)。

## 证据

第166行 dynamics 列表推导为103列，普通Ruff预镜像复核仅报E501。开发原生测量和两次独立冷读均已真实退出0，原输出逐字节一致。计划JSON保存原文行、脚本SHA以及以未变更源码重取的完整Ruff输出，与首次诊断来源分别登记。

## 允许改动

仅把 dynamics 的列表推导在方括号内分行。保持 source、read_bytes、splitlines、json.loads、求值次数和输入顺序；拒绝更改表达式或引入变量。改前单独保存预镜像，对diff逐行审查，比较前后Python ast.dump(include_attributes=False)完全相等。

## 验证与边界

先对固定SHA逐项核验，再对本轮原目录全部Python文件执行普通 .venv/bin/ruff check 并保留新回执。用原解释器 .venv/bin/python -I -B 和原读回器、工作目录与离线环境启动两个独立冷进程；写入同一已批准输出根中两个全新排他文件 cold-layout-a.json、cold-layout-b.json。两次真实退出0，新两份回执彼此且分别与旧cold-a.json、cold-b.json逐字节一致。前后原生目录全部成员、尺寸和散列不变；保留原启动与冷读日志。只允许原读回器已有的离线数值核验，禁止任何mj_step、模拟器运行、重新采样/渲染、付费和原池分配。新异常留存并另订Astra。
