# 名义探针 vault 准入诊断

## 已知拒绝

工具 ff513c，vault.stderr 终止于 get_profile→has_secret→get_secret→_access。_access 捕获权限、锁、解密乃至格式错误并统一抛 SecretStoreError；仅这条栈不能定位 lock。663 个 candidate blobs、8 个无网预算控制、真实零步 asset 保留。原主库经 mode=ro 备份到现存私有 profile.snapshot.sqlite；服务的 secret store 仍取 original 路径。零真实请求、未消耗 paid claim。

## 首选只读定位

在完全相同的 bwrap mount/user namespace、UID 与工作目录做一次纯元数据预检，保存 UID/GID 映射、euid、根及各父目录 fd 的 uid/mode、mount 标志，记录首个失败分支。当前工具视图中 / 与 /home 显示 nobody，仅为线索。_open_directory 从 / 起每级 O_DIRECTORY|O_NOFOLLOW，用 _check_ancestor 检普通目录、uid 属于 root/自己、可他写需 sticky，vault 直接父目录额外禁止组/其他写；vault 本身须 euid:0700。区分 symlink、unmapped uid、末级 mode、单文件 bind 是否有效。锁须原稳定 inode，O_RDWR|O_NOFOLLOW、普通单链接 euid:0600 及 LOCK_EX|LOCK_NB；密钥和密文由原代码 O_RDONLY，文件亦须满足原校验。任何权限/路径不符只记拒绝，不修权限/映射来伪装通过。

## 最小证据

如元数据仍不能定位，以原禁网 vault 单阶段、同候选与 snapshot 新私有日志运行一次；仅 strace -f -e trace=openat,openat2,newfstatat,fstat,statx,flock 采路径/标志/errno，禁止 read/write/pread、execve、环境、缓冲内容、密钥及输出对象，原始路径元数据只留权限0700私有目录。保存第一处相关 EROFS/EACCES/ELOOP/EAGAIN 或成功 syscall 后与源校验条件的对应。业务层拒绝即使 syscall 成功也不可武断归因密码或锁。禁止复制凭据、输出或散列密钥/密文、删建替换锁或解除校验。

## 受控恢复与验收

若证实是人为 namespace 的祖先身份/只读挂载失真，回到旧 refresh_nominal 的 ordinary owner 文件权限及 Python audit 拒网模式；优先保留同有效 UID/真实祖先视图的独立网络 namespace 与审计，使用正常授权执行通道。只允许原服务对现有锁作 O_RDWR/flock、对密钥与密文只读；保持主库只读、快照私有，无账户或 vault 内容写入。不得为绕过宿主安全审批拆除限制。重验锁 inode、所有权及候选/现存收据，避免复写 READY 或失败原件；新日志名、无 paid claim、零外发，核 get_profile 的脱敏 ready 字段和新 bundle。若观察到真实宿主 vault 配置、完整性或解密失败，原样停止，另案处理。本轮不启动 paid 或 worker、不重跑预算或资产。

## 命名空间对照

可先无秘密读对照 Standard-07 的 minimal bwrap --unshare-user --uid 0 --gid 0：新命名空间中创建受信根与父目录，仅同绝对路径只读绑定原 vault 目录、原锁单文件绑定可写，MODEL_CONTROL_SECRET_DIR 指向该原有位置。必须先在正常账号原视图证实真实全路径均已通过对应生产祖先规则，再确认 namespace 每层 uid/mode 检查、映射支持实际账号、vault/锁的设备及 inode 与原件一致，凭据文件只读、账户 DB 不可写且非特权宿主 UID。不能借空父目录替换掩盖原不安全祖先；不映射宿主 root 或额外能力。仅验证锁 open/fstat/flock/close，不打开 key 或密文。若不满足，选择原账号受控方案；两者均不能安全满足则停止。

输入清单与 SHA256 见 plan.json。
