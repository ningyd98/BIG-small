# B0 普通监督请求的严格 JSON 单次解码

Astra 基线 `69c8fce9f9bf1bb5f2f1627c625c80f24d2ab461`。本轮只批准一个 CPU 候选：优化普通 v1 `VisualSupervisionTransitionInput.from_json`，沿真实 SQLite 与内存仓储入口验证。若公开调用收益难以分辨，停止于测量；不改产品。

## 证据与边界

冻结悬停整步 8.336612044 s，返回后 apply_supervision 的宽松预算 1.311003 s。第 937 步 165 号帧有监督调用失败事件。历史 events.sqlite 主文件经绑定、WAL 为零，当前只读检查发现一行 revision=6、UTF-8 长 2,893,822 字节。历史只含两次 RESERVE_CAPTURE、COMPLETE_CAPTURE、RESERVE_PLAN；两条 COMPLETE_CAPTURE 的请求重建为 canonical JSON 后长 647,598 和 640,591 字节。没有 COMPLETE_PLAN 提交；这些大小是已提交事件的请求大小，不能充当失败请求字节或返还后耗时的证据。两个阶段开始前重新核对所有摘要及 WAL，按原 835 件清单的既有链核验所用来源。

SQLite 旧记录已有精确行命中、相邻 revision 重放及索引列核对；内存仓储也复用已验证旧字节。record.digest、revision 和 definition 已有 _supervision_fields 缓存，本轮不叠加同类缓存。两个仓储的 transition 入口均保留精确类型检查，并在事务/锁前调用 from_json(request.to_json()) 重新验证完整请求。普通 from_json 现先 _load(raw)，再调用 from_payload；后者又 _load(canonical(_plain(body)))，执行 _validate 后再次 canonical。第一遍 _load 已严格拒绝重复键、越界整数、非有限浮点及非对象，并生成完全独立的 JSON 内置对象。这是同一次调用中的重复解析/序列化；它不需要借用任何缓存的当前权限。

## A：有限 CPU 对照

1. 只读原库，不在历史库上构造 repository 实例或执行写入。确认 WAL、历史主库 SHA、条目位置和列类型，并用现有完整记录 reader 重放其历史以复核 task、revision、definition_hash、record_hash。仅抽出六条已提交事件的 request，以原 canonical 格式登记每件 SHA、大小和序号。历史未存入项记 unavailable。计时输入提前准备，不把打开数据库或导出 JSON 计入转换收益。
2. 在轮目录写一个隔离候选。仅当 cls 恰为普通 VisualSupervisionTransitionInput 且解析后的 schema 确为 ordinary v1 时，使用现有严格 _load 一次，保留现有完整 _validate，再生成原 canonical 字符串并返回新的不可变封套。不信任传入对象或重用原始未规范字符串。local-v1、子类、未知 schema 和非字符串按原路径校验及分派；不改 from_payload 的 Python 输入清洗。逐项确认 _validate 不会把嵌套输入修改成另一种输出；检查旧规范排序对多个非法项错误次序的影响，有歧义则对拒绝输入回退至原路径复现原异常。若无法证明一致则放弃该部分。
3. 对六条实际请求与一组新建软件当前作业做 AB/BA，各至多三组成对测量；每组每臂每条真实请求最多 10 次。报告墙钟、CPU、allocation 峰值、解析/编码调用次数、canonical 输出与 digest；单独报告多图像字段大请求与较小预留。然后对真正 SQLite/内存 public transition 做成对试验，在独立临时库构造**当前**合法 job/owner/lease/预算及匹配帧，分别记录新提交、重复及拒绝的全调用时间。对需历史当前状态才能复现的调用不作历史放行重演。历史已提交事件的时间只用来重建持久历史；禁止在公开 transition 中用旧 now、延长 TTL 或挪动真实源时间来获得成功。
4. 完整性负控至少覆盖重复嵌套键、整数溢出、1e999/NaN、错误 envelope、非规范空白/键序/Unicode、local-v1/子类与非法重复源。校验公开入口对篡改 observation/context、过期帧、租约、cancel、错误 checkpoint/revision、错库表索引、重复 claim/历史冲突的原返回/异常及数据库不变性，SQLite 和内存保留各自现有失败语义。输出对象独立、to_payload 返回的新字典不会污染后续调用。使用固定的当前语义软件对照或合法时间容差，禁止把动态 committed_at 的自然差异误作字节等价。冻结输入的纯解析需逐字节相等。

## B：产品准入

仅在 A 的全部等价性成立，且两仓库实际调用中的代表性大载荷路径能反复测到超过同臂噪声的收益、未造成可重复的拒绝/小请求回退时，允许将上述单一候选落入 visual_supervision.py 并补最少的针对性测试。先记录能识别双重解析的结构性 RED（旧逻辑在普通请求的同一对象重建中多一次负载解码），再 GREEN；不要把功能本来正确的输入声称为旧功能失败。保留原数据读取和写入格式、五列 SQLite 位置绑定、full history 和 successor 核对、锁/事务、取消、新鲜 now、_consume_transition、deadline 与重复返回顺序。禁止仅为实现提速省略原验证或给 _from_verified_json 开放外部入口。

定向复验 test_visual_supervision、test_visual_supervision_repository、test_visual_worker_supervision_runtime 和 test_visual_worker_supervision_execution，分别记录软件和任何需环境的测试。输出每个实际请求的测量及公开路径差异；若受限于可证前态或未达门槛，交付 no-go 和数据即可，不改产品。1.311003 s 是整段乐观上限；不能将六次解析收益全部归入失败返回，也不能将 CPU 结果报告为五秒门改善。云、硬件、EGL、物理、正式选择和独立正式评分均为零。
