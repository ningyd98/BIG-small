# 完整场景首次比对失败后的宿主驱动登记

1776 full scene first pair failed equality; 39508 depth values and 90926 RGB channels differed before any ablation. Sandbox has no /dev/nvidia0. Actual failed GL vendor was not captured.

The original host GPU backend is required for byte reproduction. Register GL_VENDOR/GL_RENDERER before projection, require NVIDIA, allocate an independent output and preserve failed full scene.

原始失败文件和程序摘要见 JSON。仅在独占宿主 NVIDIA EGL 上复核，累计限七对静态投影。完整场景不符即停止。
