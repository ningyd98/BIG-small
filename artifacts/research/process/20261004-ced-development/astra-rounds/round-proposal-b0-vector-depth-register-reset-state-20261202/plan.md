# B0 注册时复现真实名义相机初态

gpt-6.2-astra · 仅计划

1. 原 register.exit=1，run_vector_wait.py:149 在首次登记写入之前拒绝。原始首帧及三 pass 均为 26cba7ab529a8f5bb79077ef4daf612951ea331d0a452a138618bacac55c8155。A/B 两端 53 项验证已通过。保留所有原件，新诊断使用 register-reset-01.stdout/stderr/exit 与单独的本地回执。

2. 源码定位：probe_rgbd_roles.py:454–465 和 MuJoCoCaptureSession 初始化打开 RGB 与深度。B backend.py:775–779 的 reset 在任一渲染打开时将 joint1.qpos 和目标位置设为 -0.8；旧登记器:141–142 关闭两个开关，跳过关节初始化。camera.py:67–73 对 time、qpos、qvel、act、ctrl 编码并哈希，故这是实际物理初态的差异。backend.py:998 起直接以 self._data 走三 pass；_operation_camera_state 仅收集通知元数据。原始首帧未存全部状态向量，具体重建结果仍待单次本地验证。

3. 最小更改限开发适配器 nominal_geometry 与 register/run 的锁作用域。B cwd、绝对解释器 -I -B、原 S01_NORMAL_STATIC、seed=0、320×240、domain_randomization=False，设 render_rgb=True/render_depth=True。保持原 reset、当前状态和真实几何读取，不写 qpos、不替换/重算原帧哈希。reset 内 _update_sensor_frame 已自动做缓存采集；无需再主动重拍来取得几何。在 reset 后读取现有 joint1=-0.8、steps=0、commands=0、sim time=0，对当前完整物理状态算同一哈希，并逐一与原 observation.physics_state_hash、三个 pass_state_hashes 验同。仅比较模态中能跨 episode 重现的约束，新 UUID 与时钟分开保存。

4. 真实 register 和 run 重算均要在原两把共享锁内完成（当前仅 run 获锁），单次获取不递归加锁，保持无网络审计与空钥。两入口均先验证软件 EGL/llvmpipe 与宿主资源，G4 使用中则等待。负控使用已封存原 register 失败，另对纯数据变异一位的 expected hash 检查必须拒绝；匿名号、相机渲染开关以外的参数、比较项、业务路径均保持。若仍不一致，保存脱敏诊断（版本、模型 SHA、时间、向量各段 hash），停在注册前。

5. 新回执将几何标为同配置、零步复现，注明真实名义源为 attempt-00 和原首帧 SHA。登记与重算仅纳入确定性字段，不将本次 UUID 或新时钟加入相等比较；锁、配置或原始文件失配均拒绝。注册通过且与当前全部历史排重一致，方沿上一计划进行一次八步开发计时。零新增模型请求、零动作，单批与正式 B0 判据照原计划。

输入 SHA256 见 [plan.json](plan.json)。
