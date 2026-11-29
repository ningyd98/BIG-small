# BIG-small 0.1.0 开发版依赖与许可通知

适用产物为提交 `d916dc3a` 构建的 `big_small-0.1.0-py3-none-any.whl`，SHA256 为 `d52832d346f50b68d7bdb4ddc9cb0ca0f6ef25e49c155754f6abf4c94ed9d40e`。运行和构建均使用 Python 3.12.3。项目 wheel 未声明自身许可证，README 亦记载仓库未新增许可证声明。

## 实际安装的发行包

“声明”列优先显示 wheel 的 License-Expression，缺失时显示 License 的原值。许可证路径和原始分类字段均可在配套 JSON 中按发行名查找。通知数包含嵌套通知，组件清单另计。

| 用途 | 发行名 | 版本 | 声明 | 通知数 | 组件清单数 |
|---|---|---|---|---:|---:|
| 传递依赖 | annotated-doc | 0.0.6 | MIT | 1 | 0 |
| 传递依赖 | annotated-types | 0.8.0 | MIT | 1 | 0 |
| 传递依赖 | anyio | 4.16.0 | MIT | 1 | 0 |
| 项目 | BIG-small | 0.1.0 | 未声明 | 0 | 0 |
| 传递依赖 | cffi | 2.1.1 | MIT-0 | 1 | 0 |
| 传递依赖 | click | 8.5.1 | BSD-3-Clause | 1 | 0 |
| 直接依赖 | cryptography | 50.0.2 | Apache-2.0 OR BSD-3-Clause | 3 | 2 |
| 直接依赖 | fastapi | 0.136.3 | MIT | 1 | 0 |
| 传递依赖 | h11 | 0.16.0 | MIT | 1 | 0 |
| 传递依赖 | httptools | 0.9.0 | MIT | 3 | 0 |
| 传递依赖 | idna | 3.20 | BSD-3-Clause | 1 | 0 |
| 直接依赖 | pillow | 12.3.0 | MIT-CMU | 1 | 2 |
| 传递依赖 | pycparser | 3.12 | BSD-3-Clause | 1 | 0 |
| 直接依赖 | pydantic | 2.14.3 | MIT | 1 | 0 |
| 传递依赖 | pydantic_core | 2.50.4 | MIT | 1 | 1 |
| 传递依赖 | python-dotenv | 1.2.4 | BSD-3-Clause | 1 | 0 |
| 直接依赖 | PyYAML | 6.0.3 | MIT | 1 | 0 |
| 直接依赖 | starlette | 0.52.1 | BSD-3-Clause | 1 | 0 |
| 传递依赖 | typing_extensions | 4.16.0 | PSF-2.0 | 1 | 0 |
| 传递依赖 | typing-inspection | 0.4.5 | MIT | 1 | 0 |
| 直接依赖 | uvicorn | 0.54.0 | BSD-3-Clause | 1 | 0 |
| 传递依赖 | uvloop | 0.23.0 | MIT License | 2 | 0 |
| 传递依赖 | watchfiles | 1.3.0 | MIT | 1 | 1 |
| 传递依赖 | websockets | 17.4 | BSD-3-Clause | 1 | 0 |
| 仅构建 | packaging | 26.3 | Apache-2.0 OR BSD-2-Clause | 3 | 0 |
| 仅构建 | setuptools | 84.2.1 | MIT | 17 | 0 |
| 仅构建 | wheel | 0.48.0 | MIT | 1 | 0 |

uvloop 的 License 字段为 MIT License，同时附有 LICENSE-APACHE 和 LICENSE-MIT，原分类字段列出 Apache 与 MIT。httptools 附有三个通知文件。setuptools 含随包分发的依赖通知。两套环境自带的 pip 24.0 单列在 bootstrap 字段。

## 可选依赖

本次安装未启用项目 extra。下表列出各组中已经由本次运行环境安装的同名包，其他成员及版本条件见 JSON 的 optional_groups。

| 可选组 | 本次运行环境已有的同名包 |
|---|---|
| dev | 无 |
| rgbd-data | 无 |
| rgbd-research | 无 |
| ros-bridge | 无 |
| sim | 无 |
| sim-analysis | 无 |
| sim-mujoco | 无 |
| sim-observability | 无 |

## 查看与校验

在配套 JSON 的 runtime 或 build 中按发行名找到 wheel、sha256 及 notices。每条通知含 ZIP 成员原路径、字节长度、SHA256 和安装文件的比对结果。可在持有相应 wheel 的目录中运行以下命令；将成员路径替换为 notices 中的原值。

```sh
sha256sum "$WHEEL"
unzip -p "$WHEEL" "$MEMBER" | sha256sum
unzip -p "$WHEEL" "$MEMBER" | less
```

已对归档 RECORD 和安装 RECORD 分别复核。安装器生成的脚本和额外文件列在 installed_only_nonbytecode，自身无摘要的 RECORD 和生成的字节码逐类计数。审计范围为本次选中的本地 wheel 及其安装文件。原生二进制的内部组件说明以发行者随附的六份组件清单为准。

[机器可读目录](release-notices.json)
