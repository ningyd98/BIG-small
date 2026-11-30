# 同一原生训练作业的借用 ClearanceEpisode 工厂

以 24fa60d6d4edfd4af513823cd5f9b574ecdc3d1a 为基线，实施前冻结 plan.md/json 与输入摘要。原先训练单次派发入口会在没有已 attach 的 ClearanceEpisode 时拒绝。

**工厂接线。** 通过原执行发行门的训练分支先核对 mounted runtime、原分配、端翼资产、标记族与标定，在 backend.initialize 前拒绝代际错误。原注册端翼 backend 在本次 RESET 后自行保存 reset-observed.json；collection recorder 的 require_clean_reset 通过全部原核查后才登记当前 episode/scene/asset。进入同次固定 scene 与光学测量记录作用域后，工厂在 BOOTSTRAP_B、签名作业原计划就位时借已有 worker、lease、backend、robot、executor、recorder 和原注册模板。原光学身份用同次 RESET 两条边界、本次实际构建 SHA、分配字节、资产及标定生成。只有这条链通过才构造一次原 LocalClearance；它的专用深度渲染器属光学证书，借用对象收尾只关闭该证书。没有调用创建另一个作业或机械后端的 ClearanceEpisode.__init__。

**时序。** 原 STATIC_SELECTION 在 registration-handoff 前对当时 bootstrap 帧执行，目标用既有 resolved_step 和当时的像素、机器人状态计算。独立新 handoff 必须在原步号，随后接上同作业的两个 tracker、实际注册数据和同一持续证书。MOVE_ABOVE 与 APPROACH 共用原 PRE/单独 reference/FEEDBACK/同一个 executor clock。训练 MOVE_ABOVE 的真实控制器返回后仍只采原已安排的一次 POST，原 native POST 全部验收后再过光学 POST。两者通过才提交完成状态并交给下一动作。光学拒绝保留当次记录；换证书、帧、时钟、场景或租约均拒绝。原动态端翼装配在发布时将 provider 的 marker_family_id 换为 self.registration.marker_family_id；静态核查实际已发行源字节、AST 与几何注册。

**实际首阻。** 两个已发槽的原分配皆提交 4a1576203e6082968d4e5e140df3996e41235c84e1276a545017e96fff971065；目前核查的单树实际 SHA 为 511b159c390e5592383ee56575ae6c8e8841934f6c488c6654464275046d215b。两个真实输入都在端翼源码与标定核查后给出 issued optical allocation does not bind actual runtime generation。既有 prepare-only 授权门更早阻止真实启动。本轮没有在真实槽 attach 或创建 LocalClearance。下次可执行发行前，须把新工厂打入正确端翼运行树，并让作业/光学分配独立提交该运行树的实际摘要、父分配与协议、角色/场景/标定/资产/合同。若含实际运行树 SHA 的子分配本身又封入该树，将形成自引用；可使用树外不可变发行物。不能以父代 SHA 冒充实际运行代，也不能改写旧槽字节。

**证据。** 两个独立进程得到相同拒绝和原档读回。cvfix-t02 开发训练原档复核真实 RESET、资产、标定、运行代和正式光学身份函数。MOVE_ABOVE PRE 原记 CLEAR，MOVE_ABOVE POST 与 APPROACH PRE 在 856 步复用 rgbd-739cd1153f9e425a93e144e63b9c2cc1，帧与摘要一致。未把历史许可用于新槽。80 项软件测试通过；本轮八项含两槽真实字节首拒、错摘要、证书/时钟/场景/历史拒绝、跨动作 POST、条件式工厂初始化及成功与首拒清理。该工厂正控显式替代当前授权/lease、标定模型与证书 renderer，仅检验复用与生命周期；原 lease 与重复反馈负控在回归内。真实签发、初始化、RESET、积分、曝光、B03、硬件和正式试次均为零。
