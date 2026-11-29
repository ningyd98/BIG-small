# RELEASE PRE 合成夹具类型勘误

## 失败与根因

原合成驱动 held() 把 tangent 设为 list；冻结观察器从两个投影构造 np.asarray，原表达式 max(abs(tangent)) 接受 ndarray，list 则抛 TypeError。空的 controls.public.json 尚无任何负控通过记录。仅修正合成操作数表示，不改观察器、判据、阈值或真实读回。

## 实施

原 check_boundaries.py、零字节 controls.public.json 和已有 stderr/工具错误记录冻结；如仅有原终端错误，另记其来源和已知原文，不仿造 traceback。新建带版本的驱动和输出；held 中改用 np.asarray([0.,0.], dtype=float)，确认 shape=(2,)；两个历史提交的原 AST 均按 SHA 核对。隔离运行一次合成套件，不执行 extract.py、read_pre.py 或任一真实归档读回。已有四份派生输出可只读校验其摘要和既有一致性，不重算数据。

## 对照边界

沿用两个版本的 14 项原表达式用例并按版本、层和实测结果输出。delta=0 样例仅检验已认证前驱的数值条件；不得由此推断同一步隐式曝光已经认证。补充最少的全合成上游验证，实际调用原身份匹配/历史或与原 extract 共享的纯一致性断言，拒绝跨 allocation/episode、frame/checksum/encoder 步错配、缺像素仅有事件、从未来 POST 提供 PRE、伪造 OPEN 或 PLACE 回执与有序命令账矛盾。用真实冻结 record_support/stable_support 函数和纯合成行验证重复同一步不增加计数，31 条跨 240 步的唯一帧正控，重复 frame_id 或漏 tick 不得成立；闭爪 PRE 不以驻留窗口为条件。若某项只有测试自造断言或工程上无共享入口，逐项写明未验证的层，不能计为原路径通过。不得把合成夹具的 provenance 写入任何真实报告。

## 验收与止损

同时保留历史 RED 和新输出。将 14 项数值判据、上游身份/回执、连续窗口分别计数；真实结论仍限两份已封存 PRE 的七项几何均满足、具名台面位可成立、空可证历史时 relation=unknown。追加真实批、独立核算、原生、积分、曝光、动作、正式、整机、硬件及外部调用均为零。修正后若有非预期失败，保留原输出并另立计划。

输入摘要和两份历史观察器源码摘要见 fixture-amendment.json。
