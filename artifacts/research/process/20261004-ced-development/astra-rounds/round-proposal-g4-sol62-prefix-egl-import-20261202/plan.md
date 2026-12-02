# CPU EGL 开发 runner 隔离导入修复

作者 GPT-6.2 Astra。

1. 真实同宿主免费入口 -I -B 于 run_prefix.py:23 报 ModuleNotFoundError: egl_probe，退出 1；preflight-egl-03/raw 未创建，无全局 paid.claim。runner 显式插入 ROOT/src、ROOT 和 PAIR，遗漏同级 egl_probe.py 所在的绝对 HERE。隔离模式的直接脚本启动不注入脚本目录，已有 reader 引导/pytest 会掩盖这个缺口。冻结首轮三个 launcher 输出、原精确代码和已有 CPU EGL 诊断。宿主软件索引 1、受限索引 0 均指向既有 llvmpipe；宿主硬件索引 0 已拒绝。

2. 先核对输入 SHA，限改开发 run_prefix.py 模块引导：由自身 __file__.resolve().parent 得到的 HERE 放入搜索路径首位，保留其它三项和现有 run_pair 来源检查。显式引入 egl_probe 模块并在任何 EGL/仿真/付费副作用前硬校验其 __file__.resolve()==HERE/"egl_probe.py"；维持原两个函数的使用语义、设备/renderer 判据和请求槽逻辑。避免依赖当前工作目录、PYTHONPATH、reader 引导或 Ruff 导入顺序。

3. 从 /tmp 以宿主绝对 .venv/bin/python -I -B 各启动一个全新的只读进程。分别用绝对 spec_from_file_location 或 runpy.run_path（使用非 __main__ 名称）装载 run_prefix.py 和 read_prefix.py；不要预先导入任一工程模块或替它们注入路径。断言隔离和不写 pyc 标志；runner 的 __file__ 对应本轮实际 runner，egl_probe、run_pair 均解析到批准的固定路径；reader 对应本轮 reader，read_pair、run_prefix、egl_probe 均精确匹配各自固定路径。保存脚本/argv、来源和两个退出码。补原 runner 的真实绝对脚本 -I -B --help 冷启动检查，禁初始化 EGL、模型或仿真。Ruff 和已有回归独立记账。

4. 保留现有 preflight-egl-03/launcher.{stdout,stderr,exit}。新免费完整试次沿用已批准同宿主软件 EGL、原全局锁/预算及 preflight-egl-03/raw（实施前再次确认该目录不存在）。新实际启动输出固定为 preflight-egl-03/launcher-importfix.{stdout,stderr,exit}，不可覆写。新实际 runner SHA 下重建同一已批准 a/b 双冷读；只有依前轮 CPU、物理、安全、TTL、无重复 GRASP 与全部门控完整通过，才符合前轮付费准入。已有额度、硬件负控、历史失败及正式资格保持原边界。若 raw 已存在或再现新问题则保留现场另起计划。

输入 SHA256 见同目录 plan.json。
