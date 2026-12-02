# G3 冻结协议双摘要与投影绑定修复计划

2026-12-02 · gpt-6.2-astra · c20e0bbf

## 故障

prepare.exit 为 1，stdout 为空，stderr 的最后一条断言是 optical_probe.py:100。首轮已核前轮 58 项原始输入指纹及 456 项冻结源码，尚未生成盲投影。保留原始退出、日志和运行前驱动 SHA。

## 根因

协议文件的原字节 SHA256 为 da431fdb96f8b2672fb621d4ca4c87b673835f26ce874c7ce03da8fb043a7972。冻结 native_calibration_collection.canonical 以 json.dumps(sort_keys=True,separators=(逗号,冒号),allow_nan=False).encode() 产生内容字节；digest 求该字节的 SHA256。protocol_sha256 为 bca768e63e0e7a1fa5d4e4c1b0ca322f64eb8cd1c5c66fa126758942e8036a91；source_generation 另对完整 source_hashes 字典执行 digest 得 186e76435e7dc470175190622e4f3658eaaad4298e6fab214e08110d0e9112b0。历史 native_full_horizon_originals 第759–760行分别核 startup 与 source binding 的 digest(self.protocol)；Phase 5 登记报告独立列出了以上三种摘要。原断言错误地跨定义比较。

## 实施范围

仅修正研究驱动 prepare 的协议身份核验并补定向离线回归。先验登记文件 SHA 与前轮输入独立完全相等；从同代归档模块载入原 read_protocol(REGISTRATION.parent,current_sources=False) 及 digest，核实实际模块路径与指纹，按前轮已有逐件 456 SHA 检查确认证据代。历史 reader 的 current_sources=False 只表示使用冻结历史映射重建注册规范，不替代实际源码逐件校验。登记内容、两份原绑定、源代、源映射与资产/几何都须同时相符；打印三个有名称的摘要及核对结果。不采用字符串去换行、双值择一、忽略缺键、覆盖期望值或降低判据。

## 后续字段预审

读原 inventory.files 映射 55,583 项，按 bytes/sha256 逐件绑定新增 acquisition-124 文件及所用 sidecar。partial.decisions[-1].inputs 为 LIFT/POST，capture.step=6240；时钟 purpose=ADMISSION_POST、index=3、step_id=step-4、acquisition 的 ID/path/SHA 明确指向 11109，clock.checksum_sha256 独立绑定 observation_payload。注册 bootstrap=123，timeline 和 dispatch 指向有效参考 124；两者 RGB 文件同 SHA，保留各自独立 ID、时间和 depth。六次采集 123/124/7028/11107/11108/11109 的 pass_count 依次为 3/3/3/3/2/3，各自独立核实 render pass 哈希、role、step、operation、encoded_fields、frame.file_hashes、相机、光学深度。11108 的两次渲染不能充作实例图。clock 与 decisions.evaluation_at 分别取原实际时刻，采集与消费核同一 BOOTTIME domain 的真实上下界。投影只出允许的 observation_payload 字段及必要机器人状态/条件。检查真实数据类型与 path，任何字段无法精确映射即停在该项。

## 条件与验收

实施前重新核对本计划及前轮输入，生成独立新私有目录。只读 CPU 运行，禁止复用失败输出或操作冻结库。先用极小正/负控验证末行换行改变会被文件 SHA 拦截、语义变更影响内容摘要、映射变更被源代或逐件哈希拦截、将 raw SHA 填入 binding 必拒。再通过正常 prepare 入口生成投影并核对所有字段和 SHA，然后沿上轮原计划各自执行盲读、签封与解盲。任何新的根因留原件交下轮 Astra。验收仅为历史盲投影的来源完整性，正式组、仿真次数、LIFT/P7 结果均按历史记录。

输入指纹见 [plan.json](plan.json)。
