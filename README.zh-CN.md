# Code2Video for Education｜代码生成教学视频

[English](README.md) · [下载 Skill](https://github.com/wanglongxiao/code2video-for-education/releases/latest/download/code2video.zip) · [导入指南](CODE2VIDEO-IMPORT-GUIDE.md) · [更新记录](CHANGELOG.md)

**把一句话、一道题、一张截图或一份 PDF 变成动画教学视频。** 告诉 AI 要讲什么、讲给谁听，Code2Video 就能把讲解做成动态示意、立体演示、字幕和有声 MP4。

项目希望让具备相应能力的 AI 模型和 Harness 都能制作跨年龄、跨学科的课程。内置动画覆盖分数、勾股定理、微积分、引力、板块运动、化学等示例。遇到新题材，AI 可以编写结构化教案、用动态关系图讲解，或编写新动画代码供审查。

## 怎么用

1. 下载 [`code2video.zip`](code2video.zip)，导入支持自定义 Skill 的 AI Chatbot 或 Harness。没有 ZIP 导入入口时，解压后让 AI 读取 `code2video/SKILL.md`。
2. 让 AI 运行启动检查，确认能执行命令、是否已具备运行依赖及安装权限，以及是否可编写代码、调用生图和 TTS。只有聊天能力的环境无法生成 MP4。
3. 发送提示词，有题目或素材就一并上传。成片应包含 MP4、字幕、预览和生成记录。

> 用 code2video 做一个 60 秒英语动画，用切披萨演示为什么二分之一等于四分之二，讲给小学生听。
>
> 使用 code2video 生成 Pixar 风格的勾股定理日语教学视频，动态展示两条直角边上的正方形面积与斜边上的正方形面积之间的关系。
>
> 用 code2video 解答我上传的 PDF 题目，逐步讲解并验算，做成 90 秒、9:16 的西班牙语视频。

**环境就绪后，常见短片以约 3–4 分钟为目标。** 这不是实测平均值或固定承诺。首次安装、模型排队、片长、分辨率和动画复杂度都会影响耗时。

## 支持功能和默认值

| 设置 | 可选内容 | 没写时 |
| --- | --- | --- |
| 教学输入 | 知识点、文字题、UTF-8 文本、文字或扫描版 PDF、题目图片、已审查的 Lesson JSON | 提供自己的主题或问题；CLI 也可运行内置样例 |
| 受众 | 学前、小学、中学、大学、研究生 | 小学 |
| 学科与难度 | 学科可指定或推断；简单、标准、进阶 | 推断学科；标准难度 |
| 片长 | 30–300 秒，或 `auto` | 根据实测旁白加短过渡确定；无声为 60 秒 |
| 风格 | 卡通、Pixar 风格（`pixar`）、2D 漫画、写实、`auto` | 写实 |
| 色调 | 暖色、冷色、中性、`auto` | 暖色 |
| 比例 | 1:1、1:2、2:1、4:3、3:4、16:9、9:16、3:2、2:3、21:9、9:21 | 4:3 |
| 分辨率 | 360p、480p、720p、1080p、2K、4K，以短边为准 | 720p（4:3 为 960 × 720） |
| 帧率 | 通过 options JSON 设为 12–60 fps | 24 fps |
| 配音 | 开启或关闭；可接兼容的宿主工具、API，或显式选择 macOS 本机语音 | 开启 |
| 语言 | 29 种；实际音色由语音服务决定 | 英语 |
| 交付 | H.264 MP4、SRT 字幕、预览和生成记录 | 每次运行使用新输出目录 |

**语言：** 中文（`zh`）、日语（`ja`）、韩语（`ko`）、泰语（`th`）、印尼语（`id`）、越南语（`vi`）、马来语（`ms`）、菲律宾语（`fil`）、英语（`en`）、德语（`de`）、法语（`fr`）、巴西葡语（`pt-BR`）、欧洲葡语（`pt-PT`）、西班牙语（`es`）、意大利语（`it`）、俄语（`ru`）、荷兰语（`nl`）、波兰语（`pl`）、土耳其语（`tr`）、瑞典语（`sv`）、芬兰语（`fi`）、丹麦语（`da`）、挪威语（`no`）、捷克语（`cs`）、匈牙利语（`hu`）、希腊语（`el`）、罗马尼亚语（`ro`）、阿拉伯语（`ar`）、印地语（`hi`）。可用声音、字体和语言效果取决于宿主环境。

**可选素材：** 支持上传 PNG、JPEG 或 WebP 的角色图、背景图，每类最多八张。可用 0.5–300 秒的 MP4、MOV、MKV、WebM 或 AVI 参考片提取色调和剪辑节奏；若想沿用剧情结构，让 AI 先查看分镜，再按相同叙事节奏重写教案。成片不会直接插入参考片的原视频或音轨。

## 运行环境与并行

需要 Python 3.11+、FFmpeg 和 ffprobe。空间动画还需要 Node.js 20+、Chrome 或 Chromium，以及配套脚本安装的渲染依赖。生图、配音、编程和识图能力由宿主工具或兼容 API 提供，压缩包不包含模型账号。内置无声课程不需要外部模型调用。

先按[导入指南](CODE2VIDEO-IMPORT-GUIDE.md)设置 `SKILL_DIR`，用当前 Python 检查依赖：

```bash
python3 "$SKILL_DIR/scripts/run.py" preflight --for generate \
  --topic "Pythagorean theorem" --level middle --backend harness --sound off
```

依赖就绪后，试跑一条 30 秒的 360p 无声短片：

```bash
uv run --project "$SKILL_DIR" python "$SKILL_DIR/scripts/run.py" generate \
  --topic "Pythagorean theorem" --level middle --backend harness \
  --sound off --duration 30 --resolution 360p
```

**多条视频可并行生成。** 让 AI 为每个教案启动独立 `generate` 进程，并隔离工作区、输出和缓存。建议先开两个任务，再根据资源和模型限流调整。单条视频里的配音和所需插画也能并行准备。[查看并行示例](CODE2VIDEO-IMPORT-GUIDE.md#7-run-several-lessons-in-parallel)。

视频帧主要由代码渲染，按需少量生图，并复用已确认的教案、画面和旁白。生成前确认题意和方案，渲染前复核素材，能减少反复抽样和返工。新题材仍要检查教学内容和成片效果。
