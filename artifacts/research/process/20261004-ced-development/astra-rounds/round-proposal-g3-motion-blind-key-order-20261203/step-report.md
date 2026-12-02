# G3 盲读回执的帧键核验

新槽原生进程和 OpenCV 盲读均退出 0。两个独立冷评分通过原物理回执检查后，因内存整数帧键与磁盘 JSON 字符串键的排序不同，在同一断言退出 1。逐帧独立核对 601 个规范键和全部值，未发现载荷差异。[原始错误](evidence/first-cold.stderr.txt) · [真实对账](key-readback.public.json)

私有只读评分器仅在比较时统一最外层帧键，保留重复、缺失、别名、换帧与载荷变化的拒绝条件。两个新进程分别重算完整物理、同步原帧、实例及盲读结果，均退出 0，输出 SHA256 一致。原生文件与原盲读原件字节保持，本轮评分未增加物理步或扰动。[Astra 计划](plan.md) · [完整结果](../round-proposal-g3-marked-family-target-motion-20261203/motion.public.json)
