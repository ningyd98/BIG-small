# 离线相机登记勘误

原离线实例在LocalClearance构造第188行返回 ValueError: incorrect asset or camera registration；尚未读回第一帧判定。

沿用旧读回入口时遗漏实际运行使用的颜色缓冲轴深来源，默认走 dedicated 标定登记。

仅补绑原运行代使用的颜色缓冲来源，构造函数保持原校验。

以原清单摘要和来源构造，通过后重读原门全部行，再做1640单行候选。预算无新增积分或曝光。
