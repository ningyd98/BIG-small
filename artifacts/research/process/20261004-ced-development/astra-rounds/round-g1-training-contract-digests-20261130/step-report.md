# 训练合同的两套摘要

原失败是两槽 case 与共用 role 在同字段上使用不同的 JSON 分隔符。冻结输入、原始两组 SHA、修复范围见 plan.json 与上一轮 result-overlay.json。

正常资源选择由已钉住的发行索引取得 protocol SHA，再用协议内的 allocation SHA 读取父分配。相同字节完成哈希校验和严格解析，拒绝重复键、非有限数及与 JSON 类型不符的输入。case、运行代、registration 与标定字段同时核对。工厂逐字段比较规范 JSON 字节，从 protocol.role 和 allocation.case 用原发行函数复算两项摘要，必须等于原登记值。随后用原生编译器的 digest 计算同一载荷对应的两项 native SHA；结果对象同时保留父 SHA 和两组具名承诺。

正常 run_from_worker 在发令前复核已选 recipe，建合同的 role_sha256 由同一结果传入；原 build_collection_contract_v2 仍自行计算 assignment 的原生 digest。管理端签名前检查独立从该作业协议/分配重算，须与现场资源承诺相等。借用 owner 复核冻结原模板解析出的发行 SHA，再要求 native original 两个字段严格等于 native 承诺，同时保留原工厂作业、资源、租约和任务身份检查。历史已发行 borrowed_owner 源字节未改。普通模式继续通过原 compact digest 取得角色摘要。

## 零动作验收

在已发行父运行树上加载单独的内容寻址覆盖层，用实际 fit-a/b 原件和软件作业字段构造未初始化的端翼后端。两槽在正常使用的 require_execution_release 通过对应摘要检查，首拒均为 issued training build is prepare-only; execution release required。冻结原 build_collection_contract_v2 实际执行至调用下层编译函数的入口；探针在其第一条函数体语句前截断并记录 proposal_hash 和 role_bundle_hash。两槽调用参数与新生 native 承诺逐字节相符。探针使用软件占位身份和历史校准帧，不产生 original，不作为当前租约或现场证据。

覆盖槽交换、父摘要放错字段、原生承诺位置互换、把发行 SHA 放到原生字段、角色字段改动，以及 Python 中 False 与 0 相等但 JSON 类型不同等情况；重复键和 Python tuple 伪装 JSON 数组均拒绝。普通作业默认选择原通用后端和身份。result-final.json 与首次验收字节相同。未创建作业、claim、签名，未初始化、RESET、积分或曝光。没有现场借用或签名前读取正例。

## 发行边界

新覆盖层的五个文件及父代由 overlay.json 绑定，overlay-final-id.txt 与 overlay-repeat.txt 地址一致。工作树根运行 build_overlay.py 并指定本地输出目录；从父 runtime-source 目录以项目 Python 3.12 的 -I -S -B 运行 verify.py，参数为新覆盖层根目录。原训练运行树、私有发行索引、协议及分配均保留原 SHA。后续实际执行仍需获准消费的训练发布、worker/作业交接、获准运行代内的同源模块、实时租约与采集来源。独立加载的本地准备覆盖层不能通过原借用方的运行树归属检查，也没有派发资格。
