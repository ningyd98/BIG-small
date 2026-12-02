# B0 普通权限下的密封 Python 源加载实验

GPT-6.2 Astra，2026-12-03。逐件源清单、运行输入和 SHA256 见 plan.json。

## 为何开展

984576 原生八步347.308ms，来源176.524ms、租约77.672ms、其他守卫49.833ms；物理/记录/RGB-D32.873ms。即使完全扣除来源仍约170.784ms。旧实验用真实 memfd 证明字节封印，但普通 Python 仍从换名路径执行另一版。新增问题仅为真实项目导入字节能否封闭，以及与现行普通入口的兼容性。不会替换现行源检查、SQLite 重开、硬停或执行授权。

## 来源全集与界限

固定候选 src 下419个、scripts 下151个 .py（总570，完整逐项SHA见JSON）；这是可打包项目 Python 源全集，不是已执行模块数。历史146个已加载项目文件及其中101个 worker 53项外的src文件来自此前运行；原984576没有这份 imported-project.json 时不可移用旧名单冒充。按名称及路径把历史146、当前53、570、实际两进程动态集合完整交叉，记录别名/namespace/未匹配、不同版本、测试、编排器与第三方来源；禁止预定运行闭包为161或570。tests、外部轮次脚本、解释器/stdlib、site-packages、SDK/扩展及动态库、XML/纹理/配置/DB/环境和凭据不在这份Python封印内；若正常入口实际执行树外项目Python，逐项列明并将完整入口标不封闭，不自动扩大打包权限。

## 候选与前置

仅用本机普通 Linux 权限、根 .venv/bin/python 固定 Python/依赖，在新私有诊断目录构造确定性 ZIP_STORED（固定排序、名字、权限、时戳，源文件原字节，无pyc、软链接、重复或路径逃逸）。从两个独立读程建包，逐项对照570预注册SHA并核对ZIP指纹。memfd_create(MFD_ALLOW_SEALING)、写完后 F_SEAL_WRITE/GROW/SHRINK/SEAL，核验F_GET_SEALS；用 pass_fds 交接给真正 exec 的全新解释器。针对本轮候选项目名采用优先、严格 MetaPathFinder/Loader，在 zip 中以精确映射取字节→核 SHA→compile→exec；不得从ZIP中的字节码或PathFinder读取项目源码。缺件/歧义/sha不符/混合代次直接拒绝，不走普通fallback。真实来源 spec.origin 给 sealed://generation/member；packages及namespace子路径严格限制至封印表。若项目代码要 __file__ 指向真实路径，先测诚实 sealed 名称；可分列“逻辑原路径作为资源定位”兼容实验，需同时公开 spec.origin、raw-code digest及所有外部资源读；不得用伪造__file__/__spec__、软链或伪造验真结果冒充来源闭合。

## 引导与观察

独立 -I -B，启动先采 sys.modules/sys.path/meta_path/path_hooks、解释器、venv/.pth 及真实加载路径；任何预载项目模块或未知项目别名须拒绝并保留。必要时 -I -S -B 加明确只读第三方目录，不执行 .pth；先证明第三方版本及模块路径与普通基线相符。新鲜进程从只读指纹已固定的实验引导器启动，项目源码无法通过遗留磁盘包/bytecode回退。审计 compile/exec 与实际 code 对象、loader/source/hash/member及sys.modules终态；不能只查伪造得出的 origin。对编排器的 runpy、spec_from_file_location、手动 SourceFileLoader/exec、项目名别名、sys.path插入、延迟import、reload与包资源分别核验，明确普通 Python 审计不是对任意恶意同进程代码的安全沙箱。另以可用的只读系统调用跟踪复核 open/openat，区分合法普通 source pin 所读文件和实际 compile/exec 的文件；证据不足则标未证明。

## 真实入口与对照

合法正控先跑普通离线真实 scripts.probe_rgbd_roles.source_fingerprints 和原 worker 的 pin_worker_source_inventory，用实际53项及候选目录。密封新进程依次调用同入口，正常对照 cloud/edge/device 15/5/13及普通worker 53字节结果。至少加载并调用一项来自封印的真实 pilot/worker 核心功能（如 pilot_worker.compile_pilot_scene 在固定有效 SceneSpec 构造XML/配置且不创建引擎，或实际 worker 校验方法），校验函数module、code及返回值/异常等价。尝试正常 run_native 的只读 qualified_role/bind_imports 经既有历史校验路线；追踪外部 launcher 的文件读取、加载及身份约束。不得调用 main(register/run)、创建 job/租约、调用 profile、呈现历史名义为新签或 patch verifier/断言。若真实入口因路径/外部脚本而拒绝，保留首个实际拒绝、逐项视为未涵盖，继续完成可支持的核心函数证明；只能调用 toy 则本轮不可行。

以 984576 的真实登记、角色包作为只读输入，在原离线绑定后调用 RoleRuntimeBinding.validate(planner) 及原 53 项来源读回。优先在真实 PilotWorkerAttempt 构造前置检查读回，使用其类与普通来源入口核对；沿本轮零 job、零租约、零推进边界，不触发生产登记或原种子复跑。vision/tracking.py 中 Path(__file__).read_bytes() 属另一次根路径读取，若它实际执行，分别核对该读取与 sealed code bytes 并观察路径替换；仅在普通路径守卫实际拒绝被改字节且 sealed 仍执行 A 时声称相应性质。若代码要求普通可写文件路径才能工作，标记路径依赖，不能声称该磁盘文件本身被密封。

## 变更与反证

先后在一次性等深只读基线副本/负控副本用独立写者原子替换可检测的真实项目模块，再在未导入前/延迟导入前以新解释器复核。磁盘普通来源/简易行为确实看到 B；封印解释器应执行已绑定 A 的真实项目字节和可判别行为；同一场景现行普通来源守卫必须拒绝磁盘B。稳定域外数据保持相同。额外以丢失包成员、错误SHA/错MEMFD/未完整封印、污染sys.modules、意外磁盘模块与同名第三方遮蔽作负控；缺件必须拒绝无回退，原53项之外的实际加载也是审计对象。落盘/锁/创建仅限实验临时副本；所有原件、全局解释器/安装、import hook、.pth与项目源码在进程间无持久改动，试验前后核全树、源/工作区相关只读指纹。

## 定量验收与止损

两个独立冷进程按普通→sealed、sealed→普通记录封印大小、启动/校验/每模块读取/核心调用 wall与线程CPU及RSS、核心模块/入口实际覆盖数、closure漏项数和磁盘项目代码执行数。双冷读的稳定字段及源指纹一致；单列不稳定时标。闭合标准为被声明的核心端点100%实际项目Python执行字节有 sealed 记录、无磁盘fallback、全部负控拒绝、真实普通源校验仍完好；若仅局部成功，逐项列首次不支持入口与漏项计数，不进入生产替换。每组最多一套基线、候选及所列负控，不消耗设备/锁、云请求、模型、正式样本或真正物理步；新根因先另立计划。即使兼容真实入口，外部资源、租约撤销与执行提交顺序仍未被该实验闭合，整批实时门须另案实测。
