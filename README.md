# VideoFlow · 商品视频创作台

Build vertical product videos from a spreadsheet and photos. Review the script, preview the animation, then export narrated MP4s with subtitles. The ten original examples cover three layouts and two languages. Speech runs locally with Kokoro. Optional AI copywriting requires a configured endpoint.

**[Watch the workflow](https://raw.githubusercontent.com/sjq98/VideoFlow/main/output/VideoFlow-demo.mp4)** · [English product sample](https://raw.githubusercontent.com/sjq98/VideoFlow/main/output/VF06_en_film_30a758243b.mp4) · [Frame gallery](qa/contact.jpg) · [Test results](qa/REPORT.md)

在 Windows 本机批量制作中文和英语竖屏商品短片。工作台包含独立的示例库、商品编辑器、人工审核和持久化导出队列。成片保存在本机。没有发布、登录社交账号、自动上传或内置收费调用。

[49 秒操作演示](output/VideoFlow-demo.mp4)　[十条成片与字幕 ZIP](https://github.com/sjq98/VideoFlow/releases/download/v1.0.0/VideoFlow-10.zip)　[逐条验收](qa/REPORT.md)　[成片画面](qa/contact.jpg)

![创作台](qa/screen-1440.png)

## Quick start · 从 GitHub 安装

Use Windows x64, Python 3.12, Chrome and FFmpeg with FFprobe on your PATH. Run in PowerShell from the checkout. The model installer downloads two [sherpa-onnx releases](https://github.com/k2-fsa/sherpa-onnx/releases/tag/tts-models) totalling 467 MB and verifies their SHA-256 digests. Existing installations are checked for required files and left in place. Open [the local editor](http://127.0.0.1:7821/) after launch.

源码版不包含模型、浏览器、解释器或 FFmpeg。安装上述依赖后在项目目录执行以下命令。首次安装需要联网，完成后可离线制作示例。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe setup_models.py
.\start.bat
```

## 在本机启动

1. 双击本目录 [start.bat](start.bat)，保持终端开启。地址为 [127.0.0.1:7821](http://127.0.0.1:7821/)。重复启动会复用已运行的服务。只启动服务可用 `.\start.bat --no-browser`。在服务终端按 Ctrl+C 停止。
2. 启动器优先使用本地便携包中的 Python，其次使用上述虚拟环境。请安装 Chrome，后台编码会单独启动临时浏览器。样例无需密钥。请保留目录结构及写权限。
3. 首次进入默认展示十件示例。用「导入商品 → 载入 10 件示例」重新补充并勾选示例，保留同 SKU 已有编辑。「我的商品」独立保存，允许与示例库同名的 SKU。演示库中改过 SKU 的商品会作为另一个商品保留。

## 从导入到交付

1. 从 [CSV 模板](samples/template.csv) 或 [XLSX 模板](samples/template.xlsx) 开始，也可直接用 [十行 CSV](samples/catalog.csv) 或 [十行 XLSX](samples/catalog.xlsx) 及 `samples/VF01.jpg` 至 `VF10.jpg`。请勿把带 `-detail` 的细节图一起当作另一件商品导入。演示素材的第二机位会自动关联。
2. 「导入商品」中拖放表格和多张图片。先用 image 列文件名匹配，未指定时使用 SKU 同名图片，忽略大小写。仅传图片时补齐「我的商品」中缺图的行。更换已有图请用编辑区「更换图片」。上传 PNG、JPG 或 WebP，单图不超过 14 MB、2400 万像素。每批合计不超过 128 MB。
3. 导入结果列出具体错误行。重复编号保留原商品，失败行可更正后重传。每批最多 100 行，表格最大 6 MB，XLSX 只读取第一张工作表和计算值。支持 UTF-8、UTF-8 BOM 和 GB18030 CSV。价格含英文逗号时用 CSV 引号包住。SKU 中需要保留前导零时将 XLSX 单元格设为文本。
4. 点击商品进入编辑。名称、品牌、价格、卖点、SKU、口播、模板、配音和音量自动保存。「未保存」时修正输入或点击「撤销修改」。口播按换行及标点断句。中文建议约 40 至 55 字，英文约 25 至 35 词。换配音语言后也要改成该语言的文案，语言选择器不会翻译。长文案按实际音长延长视频，避免从中切断。上限 480 字符和 16 行。极长标题会缩小字号，建议优先缩短。
5. 用「试听」或播放键检查，拖动时间线定位，上一镜和下一镜快速跳转。时间轴缩略图用于识别素材，主预览和编码均执行 [同一绘制器](static/motion.js)。预览静音只控制播放，成片音量取自人声和音乐滑杆。每个语种有两种本地音色，显示名为界面别名。首次合成可能需数十秒，已有音频会缓存。
6. 可标记「审核通过」，再改内容会自动撤销审核。审核是团队复核标记，导出前会统计通过数量。勾选商品后用「批量导出」，或用「导出当前视频」。导出按当时的快照串行执行，不受后续编辑影响。
7. 在「导出任务」查看进度、回放、单条下载或下载本批已完成的 ZIP。缺图只影响对应任务，点「编辑」补图后，在失败任务上点「重试」使用最新版。中断后重新启动会把未完成的渲染重新排队。移除已完成的任务仅移除记录，保留本地文件。原商品已删除时需重新导入并新建任务。
8. 手机宽度下商品栏横向滑动，模板及表单在预览下方。服务仅监听回环地址，手机截图来自 Chrome 视口模拟，默认不向局域网开放。

| 列名 | 填写规则 |
|---|---|
| sku | 必填，最多 48 字符，字母、数字、汉字、下划线、短横线，内部可用点 |
| name | 必填，最多 72 字符 |
| brand / feature | 品牌最多 40 字符，卖点最多 90 字符 |
| price | 可留空。示例 ¥ 12.90、$ 59、€ 69、£ 24、19 USD |
| lang | zh 或 en，默认 zh |
| style | film 光影大片四镜、print 杂志留白三镜、beat 律动快切六镜，默认 film |
| copy | 口播正文，空值用明确标注的离线模板。英语配音请用英文名称和卖点 |
| image | 可选，填写图片文件名，图片需另选文件上传 |

## 可选模型与数据边界

「生成文案」提供离线模板与 AI 生成。十件演示文案为人工撰写。离线模板按规则拼接，随时可改写。AI 路径直接调用用户配置的 OpenAI 兼容 Chat Completions 接口。只在明确点击「AI 生成」后发送商品名、品牌、价格和卖点。不会传图、整张表或已有文案。未配置时 AI 按钮禁用，接口失败时保留原文。供应商可能计费。

使用已安装的本机兼容模型服务时，可在启动前于 PowerShell 设置下列环境变量。模型名要与本机服务实际加载的名称一致。

```powershell
$env:VF_LLM_URL='http://127.0.0.1:11434/v1'
$env:VF_LLM_MODEL='your-local-model'
.\start.bat
```

远端地址要求 HTTPS。若需要密钥，通过启动服务的环境变量 `VF_LLM_KEY` 提供，勿写入配置文件、浏览器、截图或提交历史。服务只在请求时构造鉴权头，前端只收到是否已配置的布尔值。不要把本地服务反代到公网。修改环境变量后先停止原有实例再重启。验收只使用了不联网的本地协议模拟服务，未进行外部模型推理。

## 文件与复现

- `app.py` 提供本机 API、SQLite 和单消费者队列。`products.py` 负责导入、资产校验和可选模型请求。`media.py` 合成 Kokoro 语音和原创器乐音轨。`render.py` 在独立 Chrome 进程执行 Canvas 动画，逐帧送入 FFmpeg，输出 H.264 yuv420p 24 fps 和 AAC 48 kHz。
- `data/workspace.db` 保存两个商品库与任务快照，`data/images` 存重编码后的图，`data/cache` 存语音、缩略图和字幕时长，`data/exports` 为运行时成片。默认文件名为 SKU、语言、模板及任务 ID 前十位。每条配套 SRT 与 JSON 时间轴清单。用户数据保存在本地明文目录，不要直接公开整个运行目录。
- `output/` 是本次固定交付副本。下载、改商品、移除任务均不会修改它。备份请在停服后复制整个 `data/`。可用环境变量 `VF_PORT` 改端口，`VF_DATA` 改数据目录，`VF_MODELS` 指向包含两个 Kokoro 子目录的父目录，`VF_CHROME` 指定 Chrome 可执行文件。不同服务使用各自的数据目录。
- 运行包采用 Windows x64 Python 3.12.10 嵌入版（`runtime/`）和 `vendor/`。本项目不需要其他工作区的代码或模型路径。依赖版本见 [requirements.txt](requirements.txt)。重建包时在新的项目副本中执行 `py -3.12 -m pip install --target vendor -r requirements.txt`，再用 `py -3.12 app.py`。保持 `models/` 和 `bin/` 的随附内容，或者在 PATH 中提供 FFmpeg 和 FFprobe。字体取自 Windows 的微软雅黑、Arial、宋体、Georgia 和 Consolas。
- 三维商品由 [studio/shoot.py](studio/shoot.py) 原创建模，20 张正式 JPEG 在 `samples/`。保留便携 Blender 4.3.2 在 `tools/`。日常导出直接使用 JPEG。拍摄脚本重跑会覆盖样例图，重建表格也会覆盖样例表格，建议在工程副本中运行。

```powershell
.\tools\blender-4.3.2-windows-x64\blender.exe -b --factory-startup -t 3 --python-exit-code 1 -P studio/shoot.py -- 1 2 3 4 5 6 7 8 9 10
.\runtime\python.exe studio/catalog.py
.\runtime\python.exe media.py
```

## 验收命令

源码版在 PowerShell 中设置 `$env:PYTHONPATH=(Get-Location).Path`，用 `.\.venv\Scripts\python.exe` 替换下文便携包的解释器路径。先启动一次工作台创建临时目录。批次复核依赖导出时的本机声音缓存和 ZIP，需在副本中先生成对应批次和演示素材，仓库没有上传本地数据库和缓存。

以下命令以项目根目录为当前目录。前三项使用隔离数据。UI 截图和批量脚本需要先启动 7821，后者会用当前示例库创建新任务并写出新交付文件。复验旧交付可直接运行最后两项。重新录制需 Playwright 的录屏 FFmpeg 辅助程序，本机已安装。迁移时若缺少它，用装好同版本 Playwright 的 Python 执行 `py -3.12 -m playwright install ffmpeg`。重新剪辑现有录屏无需安装此辅助程序。

```powershell
.\runtime\python.exe tests/test_app.py
.\runtime\python.exe tests/workflow.py
.\runtime\python.exe tests/editor.py
.\runtime\python.exe tests/screens.py
.\runtime\python.exe tests/batch.py
.\runtime\python.exe tests/demo.py
.\runtime\python.exe studio/narration.py
.\runtime\python.exe studio/cut.py
.\runtime\python.exe tests/verify.py
.\runtime\python.exe tests/report.py
```

[实测报告](qa/REPORT.md) 记录耗时、截图、字幕时间、音频指标、未验证项与可复核的成片清单。第三方组件及来源见 [SOURCES.md](SOURCES.md)。
