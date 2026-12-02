# 密封来源实验的离线端点恢复

GPT-6.2 Astra，2026-12-03。输入及端点 SHA256 见 plan.json。

1. 旧 offline_endpoint 对第20行 BASE_URL 的 ast.JoinedStr 调用 literal_eval；plain-a 在这个端点终止。两份已构建 ZIP 的 SHA 相同；保留原始 launcher、两 ZIP、首失败以及空 stdout 和退出记录。

2. 新私有 successor 仅提供冻结 BASE_URL 的读取和新的运行回执目录。先校验原 transport 文件整体 SHA256，再检查模块顶层只有一项 HOST = 普通字符串、BASE_URL = JoinedStr([Constant("https://"), FormattedValue(Name("HOST", Load), conversion=-1, format_spec=None)]) 和 PATH = 普通字符串各自的唯一简单赋值。对照冻结 HOST 及 PATH 精确字面值，手工连接字面前缀和已验 HOST，公开端点指纹须与原 https://api.openai.com（及 BASE_URL+PATH）一致。拒绝重复/多目标赋值、格式转换、附加表达式和不同文件。禁止 eval、exec 或通用模板求值；不加载真实 transport 模块、不初始化 provider。这里只处理外部研究编排常量，不能算作已封印项目模块。

3. 对本次冻结文件做正控，用内存独立改形样例做负控且不改原件；检查失败早于构造 planner。通过后按父计划启动新专用目录中的普通/密封独立 -I -B 进程，在首个核心入口之前安装原网络拒绝审计；禁读凭据、禁网络、无付费/设备/任务。保留旧探针字节，通过新 wrapper 给实际子进程传递同一精确读取实现；确认每个 child 的源码指纹和原 ZIP 指纹。重复失败、闭包差异或后续新根因照实保存另立计划。
