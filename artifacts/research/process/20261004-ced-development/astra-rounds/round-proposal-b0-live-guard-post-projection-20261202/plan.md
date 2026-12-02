# B0 活动来源核验的后继性能与原生准入

gpt-6.2-astra · 2026-12-02

## 冻结与独立复算

根树0f1eb5ed1ee711dc23c7cab7220882fffb6add43 是工作基线，候选仍以 trial/src 下 sqlite.py 和 visual_bootstrap.py 的精确SHA及完整426项manifest为准。两套 baseline、两套candidate重新按原 direct wall_ns 求中位数，probed 原始calls及独占self按组复算，表见JSON。活动大记录完整解析7→0，owned_wait 21→1；活动仍5个SQL、一个角色源验证、53项文件读取、各一次runtime/pilot租约，owned_wait仍12个SQL、4次角色/运行时租约、212项文件读取。两套候选 active 中位18.799/18.649ms，owned_wait约64ms，超过4.167ms单步实时预算。12个focused测试通过；broad suite本轮制定时尚在运行，须读取最终退出及JUnit再声称符合其验收。保持旧已验证角色及门槛，哈希变化时按真实运行要求重新核对。

## 984569决策

先不为已知软件大记录投影改善单独消耗一次原生机会。984568是此前完整行复用后的真实现场：8步493.703864ms、每次真实getter仍读库、角色验证18次145.251ms、_VisualEpisode.check_active 自身115.462ms、lease/owner114.271ms及记录器88.045ms。新投影只在合成SQLite的软件入口实测，不知道它对984568原生各项的精确净改变量。现有软件active本身已超预算，且真实旧批显示登记/记录器等独立成本，足以先检验来源路径重复工作的假设。待软件达到可量的下一份收益或新的原生问题无法用软件区分后，按下述准入仅分配一次新原生8步。984569只是搜索开始，不能预宣称其就是合格新场景。

## 下一项免费证明

用原 fresh GuardFixture/owned_wait、相同源清单与两个独立SQLite进程，在等深的临时基线与候选根各放相同范围文件，控制 trial 深路径造成父级 is_symlink/resolve 成本不等。保留原四次测量并区分旧跨根比较。对 pin_worker_source_inventory 分离 _plain_worker_sources 与排序/规范名检查、root/祖先 lexical检查、每文件父链symlink/stat/resolve、read_bytes、SHA256；现有 file_bytes 计时包装只代表被包装的字节读取，未独立包住的sha/系统调用留在 inventory self 内。lease份额细分原 active/PilotWorkerAttempt._read_lease、read_visual_worker_lease SQL取行/反序列化、WAIT policy的多次真实来源验证。旧实际记录器87ms来自_emit_operation_source 父段，不据此给新软件测试捏造回调开销。AB/BA各12次，两独立进程，原索引/文件/租约实调数、独占时钟和噪声必须一致可复核；先取无探针基线，所有运行待 broad/G3/codec 计时资源释放。

## 最小候选与拒绝条件

允许先做隔离的纯软件候选：在同一次验证/同一文件内减少纯字符串/Path对象的重复构造或复用已经核证的不可变预解析路径组件。每次仍从当前实际允许mapping复验登记身份、非规范/相对名和必需项，验证当前root及每个文件的当前真实父路径、链接、regular/containment、实际完整读取53项并重新计算比较SHA。不得把前一文件或上一次检查的可变目录/文件存在性、链接状态或已开启fd当成当前路径证明。若要用逐组件安全打开减少重复系统调用，须单独证明固定根、路径替换后观察语义、返回边界和并发变更检测；不能以同fd内容有效宽免路径/根已替换。基线+候选均用可控双线程窗口在调用前/核验间篡改同长同mtime内容、替换目录或链接、释放lease、取消/过期，验证拒绝或证明确切可见边界；不支持的并发语义写为未证，不能放行。依旧真实读全部文件和真实lease，不改身份、CAS与授权。如果只有路径层优化且不能等价缩短它，不设强行实施要求；按可证的下一个最高软件分量再立轮。

## 验证与决策

明确RED：有可定位纯重复工作、同配置输出/拒绝原契约保护、对目标重复分量的原软件证据；定向枚举全部来源、角色校验、SQLite CAS、lease和期限回归，以真实临时文件/两个仓储连接，保持现有投影12项及广泛套件结果。候选两进程目标路径均应在无包装完整 active 中比等深基线快≥4.167ms，且抽样底噪<0.417ms、owned_wait 不出现超过一个dt的倒退；否则标记收益未满足及剩余分量，不称实时可行。若无足够改进，但需要区分新的真实记录器与守卫份额，可单独登记该具体问题及通过/否证条件，先只读已有数据，避免仅因排期而动用原生场景。

## 后续原生与正式出口

broad 软件通过、候选精确版本已冻结、源root/当前角色合法、并发否决及资源门就绪才登记。沿原比较清单从984569起排所有历史/六池和已使用的984562/566/567/568及后继原件，以原几何区间比较确定唯一新场景；一真实reset、120步settle、一次8步guarded WAIT，0HTTP、零任务动作、一次启动、原时间与外部终止策略。记录每步真实读取和返回来源、lease/CAS、边界开销与模拟/墙钟，不跑过往场景或为了说明优化重发云。开发时序和5s帧/10s回复/120s worker及1:1政策全部须实测。8步未达则停止付费开槽；若8步达标仍需祖先规定的32步及后续真实时效条件。正式选择480、200离线可恢复性及P6D/P7/P8仍待各自证据。

## 四份软件原件的无包装入口中位数

| 进程 | active ms | owned WAIT ms |
|---|---:|---:|
| b0-post-cache-live-guard-01 | 21.946 | 81.241 |
| b0-post-cache-live-guard-02 | 22.296 | 72.415 |
| live-candidate-01 | 18.799 | 63.763 |
| live-candidate-02 | 18.649 | 63.664 |

## 输入 SHA256

- `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec`  `AGENTS.md`
- `2f051cb8ba3f32d3d2de3efb5f6c41ecf2336538a15a4a37dc5f4ef2d8457e5a`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-post-cache-wait-guard-components-20261202/plan.json`
- `9fd99cec2d36f1856cc32bdb4af51beb710223478af41b4f072ca995dc9d1b0f`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-post-cache-wait-guard-components-20261202/measure_live_guards.py`
- `456b160d52eb4cb74d4ffcf20ba71f945cf72bdc807d7f617c66031c0f08f0f9`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-post-cache-wait-guard-components-20261202/measure_projection_candidate.py`
- `c65f25d39be3af97ba6d57a83d81b10482213fa2a5eee08e122e2062af20b3c6`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-post-cache-wait-guard-components-20261202/measure_bootstrap_projections.py`
- `bd368a40839192b70ad21180518d6088aed689365273ac6db63b88842c30fb9a`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-projection-manifest-scope-20261202/plan.json`
- `f58f3e2a2cdeef1c7f3ce53e85235f633c4093e4a7b9117f9380793e3447555a`  `cache/research/proposal-all-tests-sol62-20261130/b0-post-cache-projection-code-01/candidate-manifest.json`
- `382dcb57165956896fbcb608de1954bf01ebb952aee9149066f9c20876cb159f`  `cache/research/proposal-all-tests-sol62-20261130/b0-post-cache-projection-code-01/manifest.origins.stdout`
- `72a56589c5302cb3dcc414d8deab0c0819cd2126c644ef7857ae7ab12dae5ff3`  `cache/research/proposal-all-tests-sol62-20261130/b0-post-cache-projection-code-01/green-focused.xml`
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`  `cache/research/proposal-all-tests-sol62-20261130/b0-post-cache-projection-code-01/green-focused.exit`
- `1c6ef775f9d733fc809489e536d3825cb15a5bdaa1479ad1dc5680e28c3d1ceb`  `cache/research/proposal-all-tests-sol62-20261130/b0-bootstrap-exact-row-native-01/registration.json`
- `30386db6e5378cca81311923cf44842947ee17c51664b44307e070fb2ed05b98`  `cache/research/proposal-all-tests-sol62-20261130/b0-bootstrap-exact-row-native-01/native-timing.json`
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`  `cache/research/proposal-all-tests-sol62-20261130/b0-bootstrap-exact-row-native-01/native.exit`
- `da9a4644bf868c7fafeb0545bc08901db4b2caa3b6a4f7daa34d4fc87c3fefd3`  `cache/research/proposal-all-tests-sol62-20261130/b0-bootstrap-exact-row-native-01/worker-source.json`
- `de5d7e7a367bf420c5f2d74dc29c39b0af2a4715bd391803ba6834e84b8a6e35`  `cache/research/proposal-all-tests-sol62-20261130/b0-bootstrap-exact-row-native-01/case/raw_episode_v3/allocation-ledger.json`
- `de95ed7cdf6b960e00598cde4b4a157ba7276040cd9d60980b5348b063ff359b`  `src/cloud_edge_robot_arm/vision/worker_owner.py`
- `77ceeecfe3b3133c5ec36bbc3a7b60ad53b24cd35ced2cbdd8cce26b6d565c80`  `src/cloud_edge_robot_arm/vision/worker_runtime.py`
- `81dd1d02e4b264adba731eec07d6921042f933b795af4e68726e29f03b7ee3e2`  `src/cloud_edge_robot_arm/research/pilot_worker.py`
- `3926212b616503724ce59d548ab67d69454808548eb381f491d33580e7a555e9`  `src/cloud_edge_robot_arm/vision/execution.py`
- `13f152693246afd4533b0eceb83d7d3f1070341538a93ee191b66d1eca46e8a2`  `src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py`
- `fcb2bb9f69f70b533b0ddf1ab081ee7c41d3c8a9c0c04117ac61c01c53feb978`  `cache/research/proposal-all-tests-sol62-20261130/b0-post-cache-projection-code-01/trial/src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py`
- `6285530f111e810c009b2ff2a8000872445c4deaab88a81d01ed82276621845e`  `src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py`
- `5e089b1608994daec50285c3a7f83166dfa51e4a373c7d4b72759a5a638a0517`  `cache/research/proposal-all-tests-sol62-20261130/b0-post-cache-projection-code-01/trial/src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py`
- `1aea1da01a7484dea082d75d5e4001dd79239b124dd971dcdbe5e25233bc46b8`  `cache/research/proposal-all-tests-sol62-20261130/b0-post-cache-live-guard-01/result.json`
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`  `cache/research/proposal-all-tests-sol62-20261130/b0-post-cache-live-guard-01.exit`
- `2360330a80d1480706cc92d2c704c5ad4d5d4b5a77569f1d41df12c9d841e659`  `cache/research/proposal-all-tests-sol62-20261130/b0-post-cache-live-guard-02/result.json`
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`  `cache/research/proposal-all-tests-sol62-20261130/b0-post-cache-live-guard-02.exit`
- `d628f3a4a314a26bf117f2e186d8867a50e9d62446a4f704c3ff3ce3401018b3`  `cache/research/proposal-all-tests-sol62-20261130/b0-post-cache-projection-code-01/live-candidate-01/result.json`
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`  `cache/research/proposal-all-tests-sol62-20261130/b0-post-cache-projection-code-01/live-candidate-01.exit`
- `069942841e7e43f9c07b712299e7074c561ccca8a0173a9ffc30e4b1cb6cea7b`  `cache/research/proposal-all-tests-sol62-20261130/b0-post-cache-projection-code-01/live-candidate-02/result.json`
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`  `cache/research/proposal-all-tests-sol62-20261130/b0-post-cache-projection-code-01/live-candidate-02.exit`
