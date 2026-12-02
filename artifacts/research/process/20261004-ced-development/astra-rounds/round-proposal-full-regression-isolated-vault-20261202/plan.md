# 隔离网络测试中的空凭据库

gpt-6.2-astra · 仅计划

1. 原 managed socketpair.send EPERM；经批准 OS network namespace 仅 lo，真实 AF_UNIX/asyncio.to_thread 已通过。相同 exact node 在后一环境退出并暴露独立错误：读 RULE_BASED profile 时 has_secret→get_secret→_access 捕获异常后重抛。冻结三组原件，不把模型库失败归为网络阻塞，也不把有新错误的测试当作通过。

2. env_for:98,113–115 的 local 虽为 0700，但显式 MODEL_CONTROL_SECRET_DIR=local/vault 优先于 XDG 和按 DB 派生命名空间。_open_directory:95–129 从 / 逐级以目录 fd 无跟随打开；_check_ancestor:275 要求 root 或当前 euid 所有，且有组/全局写权限时必须 sticky；最终父目录额外禁止任何组/全局写，vault 自身须 euid/0700。普通工具上下文可见 ChatGPT/BIGsmall/cache 等祖先为 0775 非 sticky；/ 的 UID 映射也可能随 bwrap 变化。原93行脱敏错误不能单独认定最早失败的目录。

3. 在原获批 bwrap --unshare-net、原审计与无凭据环境内只对测试专用路径逐级取 lstat/fstat 的 type、mode、数值 uid、euid 和是否符合原规则；只记录逻辑组件序号和首个拒绝原因。检查 /、/tmp 及其私有父；不要观察真实用户 vault 内容。新私有证据 current-5191-full-regression-isolated-vault-01。保留原库构造与 ENCRYPTED_FILE，不设置 SESSION_ONLY。控制 A 原 local/vault 与原环境重现拒绝；B 仅改变 MODEL_CONTROL_SECRET_DIR，在该 namespace 的可信 /tmp 下 mkdtemp(0700) 再创建空 vault(0700)（路径绝对、非链接、同 euid）；/tmp 可 01777 但不得直接成为 vault 的父目录。若 / 自身 owner 映射失败，先恢复可验证的 OS 映射或隔离的私有 namespace 根；禁止 chmod/chown 任何现有家目录或仓库。无权建立可信根则保留具体停点。

4. 同一真实服务入口 create_secret_store(test_db).has_secret(固定虚构 profile_id) 对 B 应为 False；空 vault 的正常读在无锁/无内容时直接返回，不应创建 key/token 或写入身份。仅在自建测试目录做单变量反证（0700 父变成非 sticky 0775 时应拒绝，恢复或另开 0700 父时通过）。新建测试 DB 与空 vault 独占、环境日志只做脱敏；不探测真实凭据、不向模拟 profile 添加密钥，不改产品、mock、测试断言、超时或 HTTP 模式。

5. 同一 bwrap，仅 lo，验证无外部路由、仅离线 ASGI、付费禁用、无真机、原审计保持。按前轮 exact node 原参数仅换私有 vault，要求完整 setup/call/teardown、1 passed、正常退出，并验证分片/并发各有独立 DB 和 vault。进一步用同环境复核该文件的所有七个 endpoint 及其余测试，保存新 JUnit/phase/exit。若 test_profile_save 或其他分支仍失败，封存新根因。成功后才允许前轮受影响 shard 接续，继任父进程每片使用新 0700 根，保留原证据、锁、节点对账与外部数据边界。对有意设置专用 vault 的其他测试，尊重其原有覆盖并实际验证，不能因此全局放宽权限检查。

原始证据与输入 SHA256 见 [plan.json](plan.json)。
