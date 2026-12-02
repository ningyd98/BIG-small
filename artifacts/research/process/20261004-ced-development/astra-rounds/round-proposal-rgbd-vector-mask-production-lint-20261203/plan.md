# RGB-D 向量掩膜的可选依赖异常边界

GPT-6.2 Astra · f1d7647dcb9328efb02ee58ce958c0f3e83a27be

## 首次失败

根 .venv/bin/ruff check 在实际应用旧 B 后退出1，B904 指向 observations.py:70 的 fallback ValueError。当前工作区 SHA 与旧 B 的 4b34e24c… 完全一致。ModuleNotFoundError 仍在处理时执行了标量校验，会给坏深度异常附加导入异常上下文。独立保留原输出和退出码；未发送付费请求。

## 唯一生产修改

仅改 validate_pair 中 NumPy 探测/分支的几行：保留 try import numpy as np；except ModuleNotFoundError as exc 中保持 if exc.name != "numpy": raise，真正缺 NumPy 时只赋本地 np = None。退出异常处理后 if np is None 执行基线 struct/math 校验；else 原样执行 <u4 fast path。无 noqa，不强制安装 NumPy，不 catch ImportError，不用 from None 隐藏当前异常。文件其余内容、校验顺序/文本、处理长度、mask和 SHA 不动。输出新 production SHA 和最小 diff；旧 B 仅为修复前输入，不能要求新文件还等于旧 B。

## 针对性验收

先固化原 Ruff argv/版本/stdout/stderr/exit，再以相同 root 配置执行 Ruff check 与定向 format check。以实际不含 NumPy 的 base-only 环境验证正常掩膜和坏深度原始 ValueError；观察 Pydantic 包装前的异常或 errors()[0].ctx 保留的 value error，确认在干净调用中 __context__、__cause__ 均未被 NumPy 导入失败污染。用受控导入负例模拟 NumPy 的子依赖缺失并核验原异常传播；独立 NumPy 环境核验快路。差分验证 signed zero、非正规/非有限/负数、最大尺寸、错误优先级、65,551位型和三真实帧，保存原 wire 和 mask/录制回执等价。任何另一异常保留并暂停关联修复。

## 父轮延续

冻结 f1d7647d 的 base、历史 B、最终当前生产源码为三套独立 manifest，显式固定各解释器 cwd/导入与读源路径。沿父轮的 CPU A/B/BA、真实当前应用四次 Sol 名义角色请求（单在途、无重试，最多四个 POST）、既有10秒有效期、当前角色旧证据拒绝与零派发、真实设备 GPU RGB-D/实例以及条件满足的单槽600步/601帧和两次冷读。只有最终源码/夹具通过才发请求，不为旧 B 付费、不替换现行 profile。研究原件、生产新增 SHA 和实测阶段分别记账。此计划不授权更改其他生产代码。

## 输入 SHA256

- 4b34e24c84cb1e088047d7e3a04defb116f8d1ab3b5ee876c7f7f768e8661166  src/cloud_edge_robot_arm/vision/observations.py
- 42c9f8b171a72038bfd3c7ad16371580fed898f7b3a7ad730067a46ea4e50dbe  pyproject.toml
- 333b1837cff77bdfce9344cf40f7617064570e1e3c08c881d6942316e9a250fe  tests/test_rgbd_observations.py
- e4ca7851de700b7335bca006729ef3f471947e4e52909cf72092fe7fdc230d83  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-rgbd-vector-mask-production-20261203/plan.json
- 28b814d38dace18dd2295c4580aaf379d6296bf5771a08dbde16b2aeaaace34a  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-recording-critical-path-20261202/isolated-candidate.patch
- 9956fa3de7cac105eb559da2916266cf5f974fda8104ca67525cbf59a6b7ffcb  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-recording-critical-path-20261202/comparison.public.json
- d4e6811e6c1a3f552f36891b56105589cd26f5c7267422bbcd9b05e636807edd  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/base-manifest.json
- 1114e6b2de4107ae516f12f8972fcb3b6f71eae7ae5a45bf93adfeb4aa673bb8  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/base/src/cloud_edge_robot_arm/vision/observations.py
- 4b34e24c84cb1e088047d7e3a04defb116f8d1ab3b5ee876c7f7f768e8661166  cache/research/proposal-all-tests-sol62-20261130/b0-recording-critical-path-01/B/src/cloud_edge_robot_arm/vision/observations.py
- 1a90e200f6344a1fbe9240441172fac1eb36574ccaccf707bc1d6d035679a4ba  cache/research/proposal-all-tests-sol62-20261130/b0-recording-critical-path-01/no-numpy.json
- 4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/lint-first.exit
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/lint-first.stderr
- 95896dcb7611c943cc8e3fc7cea0fb54caba4e9d48fb52298971b83a93857c4c  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/lint-first.stdout
