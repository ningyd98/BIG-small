# B0 原生负控宿主回执收流修订

首启 revoke-before-a 实录 wall_ns=2322360400、barriers=[]、exit=-9。text=True 的 str 写入 xb 触发 TypeError；finally 投递 None，主线程将其视作 EOF，再等父进程 2 秒。原 host_error=HOST_DEADLINE 和 outer_timeout_taken=true 原样保留；单调时长未到 175 秒。该试次没有签发 owner token 或执行撤销，不能计入安全或性能验证。

只在独立 sibling 派生两个宿主文件。优先让 Popen 的协议管道使用 bytes，stdout 先逐字写入并 flush，再 strict UTF-8 解码供原 JSON 行协议；stdin 将原固定文本按 UTF-8 原换行编码。保持 stderr 原二进制重定向。这样不会因文本管道的自动换行转换而丢失 CRLF。签发子进程既有 text=True 不动。signed serial6、worker/tool 输入与场景逐件复核；若宿主修订触及受签内容则停止。

队列分别传 LINE、实际读尽后的 EOF、包含异常类型与原因的 DRAIN_ERROR。只在成功持久化后向业务交付行。读写或解码失败时立即向父层报错、禁止解锁下一屏障；收尾有限终止/kill/wait/join，记录原始错误、清理原因和真实返回码。EOF 后原 2 秒 wait 超时单列，未收齐协议单列；仅单调时钟真正达到原绝对 175 秒才可标 HOST_DEADLINE。保留 120 秒内部期限。

无业务子进程先复现旧 str/xb 首错；验证多行、分段写、非 ASCII UTF-8、LF/CRLF 及正常 EOF 的原始字节/SHA 等同，固定 stdin 命令逐字等同。验证无效 UTF-8、sink 写/flush 失败、EOF 后仍活、独立真到期，各自给出独立诊断与真实父 wait；不得误签屏障、吞掉线程异常或伪报长超时。

前置全过后仅用相同签代、原 lease/锁、umask 077 与新独占父目录下同名 revoke-before-a，保留旧输出。核真实绑定、独立 writer 撤销提交、首次后续检查按预期拒绝、零普通动作及安全收尾。保存原双流、屏障、退出与时标供两次独立冷读。此次计划不启动正式 A1/B1/B2/A2；出现新失败原样封存。

## 固定输入 SHA256

- `51f1c7b93e3f1301a9cd9ce9dc59ea426cae05af73fa4f343ac58276df2a3e86` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6/tools/arm_launch_protocol.py
- `90b62888c42c5ea9e457af0775e99cebd29d142ee7907ee696c59a40ef2bc3bd` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6/tools/launch_native_diagnostic.py
- `39777d8df7b77a29911653c770a2da072b104edfe947bd203fe114da019c7610` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6/native-negative/revoke-before-a/host.json
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6/native-negative/revoke-before-a/stdout.jsonl
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6/native-negative/revoke-before-a/stderr
