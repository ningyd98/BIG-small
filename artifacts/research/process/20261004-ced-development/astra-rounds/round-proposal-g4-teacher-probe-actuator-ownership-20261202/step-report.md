# 教师诊断的执行器证据

初次两臂均完成 LIFT，但场景重建清空了预先安装的执行器观察器，比较器把两个空数组判为一致。将观察器按原生产者顺序放到场景重建之后，并要求每侧的行数、步骤、命令序号和 episode 相符。复跑时 3,301 行物理记录、3,300 行执行器记录和 521 条命令逐字段一致。空数组、对称截断、重复行、缺步、逆序和单侧控制值篡改均被拒绝。[原初步对照](preliminary.public.json) · [完整对照](../round-proposal-g4-offline-teacher-capture-cadence-20261202/prefix-comparison.public.json) · [反证](../round-proposal-g4-offline-teacher-capture-cadence-20261202/prefix-counterexamples.public.json)
