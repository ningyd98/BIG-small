# B0 断网预检的真实角色读取差异

断网 preflight A 在 run_native.py:136 的 available/scope 合取断言退出；报告摘要和旧cold-A/B相等的前序检查已过。旧 stderr 没有 verifier.errors，不能据此判定具体缺件。宿主同候选解释器在原目录和归档 available=true 是已报告的对照。worker/仿真未启动。报告记录旧绝对 config_path，原包装器没有挂其独立 /tmp 根；这仅是待证假设。

先封存原件并在新0700目录运行只读诊断。按原 bwrap 参数、cwd、模块加载次序和解释器，仅调用同一 verify_role_probe_evidence(role_dir) 并输出 available/scope/经脱敏的 errors、模块__file__/SHA、Python与依赖版本、白名单路径存在/regular/sha、mount与netns标识；不要输出完整report、wire、环境或凭据。宿主同参数再取只读对照。区分 available=false、scope不符、源文件不可见、导入根不同、HOME 缓存或依赖版本差异。若 errors 无法定界，仅对该离线进程做受限文件访问跟踪，定位确切 errno/路径，隔离日志私存。

仅按已证根因修新私有 preflight-only 包装器：若确证原 config_path 缺失，核归档与原叶均和 report.config_sha256 相同，只将此 YAML 只读挂回原绝对叶；严禁替换报告路径/摘要。其他已证依赖只允许最小原字节RO挂载或恢复既有受管 import 路径；若依赖涉及网络、秘密、可写源码、不同provider或源代，停止另案。保持 --unshare-net、清环境、禁付费、原 verifier 与 scope；不挂整 HOME 或旧工作树。

新输出双独立冷读，均要求 available=true/errors=[]/NOMINAL_PROBE_ONLY、固定 bundle/source以及原角色/物理范围，附缺挂载或错摘要的私有负控仍拒绝。只在此结果成立后可完成原 preflight 的纯读阶段，限定 stage=preflight，核无 claim、worker、相机或 HTTP；此轮不启动任何后续槽、不重发付费请求。原目录与首次失败不覆盖。

## 输入 SHA256

- 0bacf0fae9121389ef36ea306c8125a8fb8618d662f500eff9cd0270d25f7f9e  /tmp/bigsmall-b0-preplan-evidence.0dUAtx/native/preflight-a.stderr
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  /tmp/bigsmall-b0-preplan-evidence.0dUAtx/native/preflight-a.stdout
- 6b3721b5e679444462c74cd629c2a3f5b645d8a74e163001c9fffb94820b0356  /tmp/bigsmall-b0-preplan-evidence.0dUAtx/native/runtime-manifest.json
- f765139a555b94941fff8f74a1d716db5ee690023f5977b2516b9d44ddd38977  /tmp/bigsmall-b0-preplan-evidence.0dUAtx/enter_native.sh
- 441d9806dd06ed695d2cf19ca5be48105b63270384a3c8d4487ee2ddcc421ded  /tmp/bigsmall-b0-preplan-evidence.0dUAtx/run_native.py
- bc356e95951705e7a734431f0dfbf2a06a0aa0be310090c4fbcf328446913a99  /tmp/bigsmall-b0-preplan-evidence.0dUAtx/isolated/src/cloud_edge_robot_arm/research/freeze_evidence.py
- 2d82d3ef391e46c5009e4bf011c840a40f3b14879361106a9c26060b9e9a2463  /tmp/bigsmall-b0-preplan-evidence.0dUAtx/isolated/scripts/probe_rgbd_roles.py
- 0546688b66b3753c37e2cc03b20d96e501a6dce38421ed19a3c496c006e44aa5  cache/research/proposal-all-tests-sol62-20261130/b0-current-41628692-sol-role-20261205/role-evidence/nominal/probe/role-probe-report.json
- 3d3acef14cd4516abc6eb011b669c92cb159c4b4e1f1a31cbbcc0ed9f4957705  cache/research/proposal-all-tests-sol62-20261130/b0-current-41628692-sol-role-20261205/role-evidence/cold-a.json
- 3d3acef14cd4516abc6eb011b669c92cb159c4b4e1f1a31cbbcc0ed9f4957705  cache/research/proposal-all-tests-sol62-20261130/b0-current-41628692-sol-role-20261205/role-evidence/cold-b.json
- 9ec3f29c9a8c60b7206a55c531b64023b893a9d006975e1efb8b50856cbd8bb8  /tmp/bigsmall-b0-role-current.UyQQ8c/role-runtime/configs/research/ced_roles.yaml
- 9ec3f29c9a8c60b7206a55c531b64023b893a9d006975e1efb8b50856cbd8bb8  cache/research/proposal-all-tests-sol62-20261130/b0-current-41628692-sol-role-20261205/role-runtime/configs/research/ced_roles.yaml
- 0663bf2029b1e2b1959db5b37128f2da8cc9f7944f3023b9a635dd451374f743  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-preplan-original-physics-20261205/plan.json
