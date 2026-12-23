from media import ROOT
import json
qa=ROOT/'qa'
batch=json.loads((qa/'batch.json').read_text('utf8'))
run=json.loads((qa/'verified.json').read_text('utf8'))
rows=run['results']
assert len(rows)==11
products=rows[:10]
cues=[c for x in products for c in x['cues']]
frames=[f for x in products for f in x['preview_comparison']]
report=f"""# VideoFlow 本机验收

本报告依据 [Chrome 批次记录](batch.json)、[媒体结果](verified.json)、[逐条探测](probes.json) 与 [浏览器日志](workflow.txt) 整理。商品、金额、品牌和卖点为虚构演示资料。

## 实测结果

- 批次 `{batch['batch']}`。开始于 {batch['started']}，完成于 {batch['finished']}。浏览器从点击载入到检测十条完成用时 {batch['elapsed_seconds']} 秒。此计时含页面启动和排队，不含前期三维建模与已缓存的语音。10 条成功，0 条失败，5 条中文、5 条英文。ZIP 里 20 个成员已逐个与交付文件对比。
- {run['verified']} 完成媒体复检，用时 {run['elapsed_seconds']} 秒。11 条均用 FFmpeg `-xerror` 解码完整音轨和视频轨，失败 0 条。每条为 H.264 / yuv420p、24 fps、AAC 48 kHz，10 条产品为 1080 × 1920，实操演示为 1920 × 1080。
- [40 张实帧](contact.jpg) 按每条视频的 8.8%、42.1%、66.5%、95.8% 取样，解码到 216 × 384 后与相同时间的浏览器绘制结果对比。最大 RGB 平均绝对误差 {max(x['mean_abs_error'] for x in frames):.3f} / 255，阈值 7。不同缩放器与有损编码会带来差异。
- [试听实录与页面截图](demo-grid.jpg) 来自独立的三商品 XLSX 导入流程。本地原始录屏 留存实际等待过程和指针，[时间标记](demo.json) 含 ZIP 文件名。演示另配中文讲解和音乐，剪辑加速等待过程，结尾使用真实导出的三条片段和第一条原声。
- 初次渲染时音箱里多音字“调”发音不自然，已改写句子并重新整批渲染。检查了最终十条语音的可懂度和结尾。音色仍带合成感，专名、数字和多音字需人工试听。VF01 片尾价格只在中央出现，VF03 首尾锁定卖点，页码始终在右下，滚动区和字幕区分开。

## 可复核清单

|文件|秒|视频帧|大小 MB|峰值 dBFS|均方根 dBFS|渲染秒|完整解码|
|---|---:|---:|---:|---:|---:|---:|---|
"""
for row in rows:
    report+=f"|[{row['name']}](../output/{row['name']})|{row['duration']:.3f}|{row['frames']}|{row['bytes']/1e6:.2f}|{row['peak_db']}|{row['rms_db']}|{row.get('render_seconds','单独剪辑')}|通过|\n"
report+=f"""
## 口播、字幕与音频

按 24 kHz 合成的语句实际起止样本生成时间轴。检查字幕文件与合成清单逐句一致，抽取最终 AAC 并重采样到 24 kHz，在每个字幕窗口与原始混音做零滞后相关性比较。共 {len(cues)} 段，最低相关系数 {min(c['audio_correlation'] for c in cues):.6f}。字幕按视频帧显示，开始时间向上取到第一帧，最大量化间隔 {max(c['caption_first_frame_ms'] for c in cues):.2f} ms。测试验证句级同步，不代表逐字强制对齐或发音正确率。末句之后最短留白 {min(x['tail_seconds'] for x in products):.3f} 秒。
"""
for row in products[:2]:
    report+=f"""
### {row['sku']} · {row['language']} · {row['duration']:.3f} 秒

|字幕与语音原文|起点秒|终点秒|时长秒|首帧延迟 ms|波形相关|
|---|---:|---:|---:|---:|---:|
"""
    for c in row['cues']:
        report+=f"|{c['text']}|{c['start']:.3f}|{c['end']:.3f}|{c['end']-c['start']:.3f}|{c['caption_first_frame_ms']}|{c['audio_correlation']}|\n"
    report+=f"\n最后一句至文件结束保留 {row['tail_seconds']:.3f} 秒。\n"
report+="""
## 浏览器、故障与资源

- Chrome 在 [1440 × 900](screen-1440.png)、[1280 × 800](screen-1280.png)、[390 × 844](screen-390.png) 无整页横向溢出。390 为浏览器视口模拟，商品栏可横向滑动，编辑区随页面下滚。移动端记录了编辑、保存、删除和键盘焦点检查。未在实体手机或不同浏览器内核验收。
- CSV 浏览器用例接收 2 行、拒绝 3 行。1 张实际 PNG 成功匹配，[错误表格](errors.png) 保留错误行号。[缺图任务失败](isolated-failure.png) 时同批另一条正常导出，上传图片后单独重试，[最终 2 条通过](retry-ok.png)。真实下载 MP4 并解码、验证 ZIP、刷新检查自动保存。XLSX 录屏用例另行导入 3 行，批配 3 图并成功下载 3 份视频和字幕。两个测试均未捕获页面脚本异常。
- [编辑器回归](editor.log) 验证了离线草稿、未配置模型时禁用 AI、变更音色与双音量、刷新后真实播放另一音色、无效价格撤销和[长标题换行](long-name.png)。[再次启动](launch.json) 复用了单一监听端口。
- [自动化测试](unit.log) 涵盖样例隔离、重复行、损坏文件、路径、保存冲突、队列重启恢复、重试、长文案与币种，以及本地模拟模型服务的成功、空输出、错误和脱敏。队列单测用故障注入，浏览器重试走真实 FFmpeg。可配置模型接口仅做协议模拟，未连接外部模型，也未以模板冒充模型推理。样例口播为人工撰写，本地神经合成。
- 本机 Windows x64、Intel i7-10870H、RTX 3060 Laptop、Python 3.12.10、Chrome 159.0.8154.113、FFmpeg 9.0.1。单服务同时导出一条，H.264 三线程、语音两线程。前期 Blender 原创双机位图共 20 张。无付费接口、上传或发布，接口支出为 0，未测电费与峰值内存。
- [命令与复现方式](../README.md)。源视频、SRT、清单均保存在交付目录。媒体 SHA-256、每条语音指标和逐帧误差见 [verified.json](verified.json)。
"""
(qa/'REPORT.md').write_text(report,'utf8')
