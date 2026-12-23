# 素材、模型与工具来源

## 本项目原创内容

商品为虚构，未使用第三方商品照、商标文件、音乐片段或网络图库。SUNDA、MAISON RUE、VELA、MORI、TONAL、LUNEA、MELLO、AOMI、TICK、FEU 是演示命名，未做商标清查。场景由 Blender Python 脚本构造几何体、程序化材质、灯光和相机。贴标、动画、界面图形、配乐合成及演示剪辑分别见 `studio/shoot.py`、`static/motion.js`、`static/app.js`、`media.py` 和 `studio/cut.py`。文案由本次制作编写。语音来自本地神经模型。字体使用本机 Windows 字体，不附字体文件。

参考仓库 [Full-chain-AI-automated-generation-of-viral-videos](https://github.com/sjq98/Full-chain-AI-automated-generation-of-viral-videos) 仅提供审核、素材和任务流程参考。未复制仓库代码、商品、浏览器配置、账号或发布器。

## 便携版和第三方组件

GitHub 源码仅包含应用、制作脚本、演示素材和测试记录。下文的运行库、模型和工具路径指向独立的本地制作环境。

| 组件 | 来源与随附声明 |
|---|---|
| Kokoro English v0.19、Kokoro int8 multi-lang v1.1 | 安装脚本从 [sherpa-onnx 语音包](https://github.com/k2-fsa/sherpa-onnx/releases/tag/tts-models) 下载。两个目录各含 Apache 2.0 的 LICENSE、词表和发音数据。上游 [Kokoro 82M](https://huggingface.co/hexgrad/Kokoro-82M)、[Kokoro v1.1 zh](https://huggingface.co/hexgrad/Kokoro-82M-v1.1-zh) |
| sherpa-onnx 1.12.40 | 本地语音引擎。便携包许可声明在 `vendor/sherpa_onnx-1.12.40.dist-info/licenses/`，上游 [k2-fsa/sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) |
| FFmpeg、FFprobe 9.0.1 | 本机已安装的 Gyan essentials build，复制可执行文件与 许可文件 `bin/LICENSE`。[构建来源](https://www.gyan.dev/ffmpeg/builds/) |
| CPython 3.12.10 | [Windows x64 嵌入版](https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip)，许可在 `runtime/LICENSE.txt` |
| Blender 4.3.2 | [Windows x64 便携版](https://download.blender.org/release/Blender4.3/blender-4.3.2-windows-x64.zip)，随附版权声明在 `tools/blender-4.3.2-windows-x64/`。只在重拍三维素材时需要 |
| 其他 Python 组件 | 按 [requirements.txt](requirements.txt) 锁定，来源 PyPI。许可证和版本元数据随 `vendor/*.dist-info` 保存。Chrome 使用本机安装版本 |

此处列举交付目录里已有的说明文件，未对第三方组件或语音训练资料做独立权利审查。向第三方重新分发运行包前应逐项复核组件、发音数据、字体和依赖的条款。更换商品图后需自行确认相关授权。
