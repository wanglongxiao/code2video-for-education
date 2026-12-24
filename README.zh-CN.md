# Code2Video 教学视频 Skill

[English](README.md) · [下载 Skill ZIP](https://github.com/wanglongxiao/code2video-for-education/raw/refs/heads/main/code2video.zip) · [导入指南](CODE2VIDEO-IMPORT-GUIDE.md) · [更新记录](CHANGELOG.md)

**把知识点、题目、PDF 或人物图片变成动画教学视频。** Code2Video 支持知识讲解与逐步解题，输出带旁白、字幕和教学动画的 MP4，也支持无讲述人、无声视频，以及可离线重渲染的视频项目。

当前版本 **0.19.0** 为完整独立 Skill，不依赖 TRAE、特定宿主 LLM、原工程、厂商 SDK、系统钥匙串或云存储账号。宿主需要能读取文件、执行命令并调用所需工具；导入 Skill 本身不包含模型、付费 API 权限或渲染机器。

## 如何使用

1. 下载 [`code2video.zip`](code2video.zip)，通过 AI 终端的自定义 Skill 功能导入。如果终端不支持 ZIP 导入，解压完整的 `code2video/` 文件夹，让助手读取其中的 `SKILL.md`。
2. 让助手执行环境预检。基础依赖为 Python 3.11+、FFmpeg/ffprobe；空间动画还需要 Node.js 20+、Chromium 和固定版本的渲染依赖。纯聊天终端需要另外连接执行环境。
3. 选择宿主已连接的工具（`--backend harness`）或直接 API。默认使用 ModelArk HTTP；其他兼容 API 需要自己的地址、密钥和可用模型。通过私密配置界面或本地脚本输入密钥，不要发到聊天中。
4. 输入提示词并上传素材。助手检查教案、准备必要素材、渲染并验证成片。完整命令见[导入指南](CODE2VIDEO-IMPORT-GUIDE.md)。

宿主继续使用你当前选择的 LLM。内部 API 的模型参数不会切换宿主模型；Harness 通过请求/响应文件协议对接工具，不会自动发现所有终端里的能力。

## 可直接复制的提示词

**知识讲解，无讲述人**

> 使用 code2video，为小学生生成英文 60 秒“圆形面积”教学视频。暖色、Pixar 动画风格、16:9、720p、有旁白。把圆切成扇形并重新排列，用动画说明 A = πr²。不要添加讲述人。

**上传图片作为讲述人**

> 使用 code2video，以我上传的插画角色为讲述人，生成英文 40 秒“人体消化系统结构”教学视频。配音采用青年女性方向，口型跟随真实旁白，配合自然的头肩和可见手臂动作。人物与消化系统动画融合在同一个场景中。

**PDF / 截图解题**

> 使用 code2video，解答上传 PDF 第 2 页的题目，面向中学生。完整保留题目条件，逐步讲解并验算答案。西班牙语旁白，90 秒、9:16、1080p。

**大学内容，自动时长**

> 使用 code2video，讲解大学阶段的导数与切线。真人风格、冷色、英语旁白、21:9。根据完整旁白自动确定时长，控制在 30–300 秒。

**无声视频与参考样片**

> 使用 code2video，生成无声 30 秒的勾股定理 3D 动画，16:9、720p。参考上传视频的色彩和节奏，重新设计教学动画。

提示词中的“40 秒”“1.5 分钟”由助手换算成秒。CLI 的 `--duration` 接受 `40`、`90` 等数字或 `auto`，不接受 `40s`、`01:30`、`1.5m`。

## 支持的功能与输入

| 类别 | 支持范围 |
| --- | --- |
| 教学内容 | 知识点讲解、题目解答；数学、物理、化学、生物、语言、历史、地理、经济等学科 |
| 学习阶段 | 学前、小学、中学、大学、研究生；简单、标准、进阶难度 |
| 文字输入 | 主题、完整题目、UTF-8 TXT/Markdown、已检查的 Lesson JSON |
| 文档输入 | 未加密的文字 PDF、扫描 PDF、带图示的 PDF；支持页码或关键词选择 |
| 题目图片 | PNG、JPEG、WEBP |
| 制作素材 | 人物图片、透明讲述人、背景图、本地参考视频 |
| 教学动画 | 数学图形、移动物体、描边关系、特定学科的空间场景、明确选择的板书或桌面演示 |
| 讲述人 | 去背景、审核过的音色和年龄方向、音频驱动口型、脸部/肢体关键点、已注册的动作姿势 |
| 配音 | 默认 Seed Audio 1.5；可选原生 Seed Speech、兼容 TTS 或宿主工具；无声模式跳过合成 |
| 复用 | 按哈希校验教案和素材、校验音色绑定、保存口型轨道、离线重渲染 |
| 输出 | H.264 MP4、SRT 字幕、预览帧/缩略图、教案/选项、`prepared.json`、素材及生成/验收记录 |
| 新动画 | 可生成动画代码草稿供检查；不会自动执行模型生成的代码 |

题目文件最大 **20 MiB**，规范化后的文本最多 **6,000 字符**；题目图片每边不超过 **2,200 像素**，且不超过 **2,000 万像素**。每题最多选择 4 页 PDF；超过 4 页需指定 `--pages` 或 `--query`。关键词选页支持最多 200 页的文字 PDF，扫描书籍需明确指定页码。详见[输入说明](code2video/references/inputs.md)。

上传讲述人需要测量嘴部位置，并确认配音方向。年龄方向属于创作要求，不是从人脸判断真实年龄。肢体动作需要可见关节及相应关键点，不会凭空补出被裁掉的手。口型和肢体目前为轻量 2D 变形，不等同于完整动作捕捉。参考视频的色彩/节奏分析不能代替针对新主题的分镜设计。

## 参数与默认值

不写色调和风格时，所有阶段均默认 **暖色 / Pixar**。只有明确选择 `auto` 才会按照学习阶段和难度自动选择这两项。

| 参数 | 可选值 | 未填写时的默认值 / `auto` 行为 |
| --- | --- | --- |
| 学习阶段 | `preschool`、`elementary`、`middle`、`university`、`graduate` | 小学 `elementary` |
| 学科 | 任意简短学科名 | `auto`：从输入推断 |
| 难度 | `easy`、`standard`、`advanced` | 标准 `standard` |
| 色调 | 暖 `warm`、冷 `cool`、中性 `neutral`、`auto` | 未填写：暖；auto：低龄暖，大学/研究生或进阶冷，其余中性 |
| 风格 | 卡通 `cartoon`、`pixar`、`3d`、漫画 `comic`、真人 `realistic`、`auto` | 未填写：Pixar；auto：低龄 Pixar，大学/研究生或进阶真人，其余漫画 |
| 时长 | **30–300 秒**数字，或 `auto` | 自动：完整旁白实测时长加短过渡；无声自动为 60 秒 |
| 比例 | `1:1`、`1:2`、`2:1`、`4:3`、`3:4`、`16:9`、`9:16`、`3:2`、`2:3`、`21:9`、`9:21`、`auto` | `16:9` |
| 分辨率 | `360p`、`480p`、`720p`、`1080p`、`2K`、`4K`、`auto` | `720p` |
| 声音 | `on`、`off`、`auto` | 开启 `on` |
| 语言 | 下方 29 种代码，或 `auto` | 英语 `en` |
| 演示形式 | `auto`、空间场景 `spatial`、板书 `board` | 自动选支持的主题场景；板书需明确选择 |
| 帧率 | 通过 options JSON / Python 设置 12–60 | 24 fps |
| 语音提供方 | `auto`、`seed-audio`、`seed-speech` | `seed-audio` |
| 讲述人音色方向 | 男性方向 `masculine`、女性方向 `feminine`、中性 `neutral` | 每个发声角色都需确认 |
| 讲述人年龄方向 | 儿童 `child`、青少年 `teen`、青年 `young-adult`、成人 `adult`、年长 `older-adult` | 未填写按成人叙述 |
| 原生 Seed Speech | 兼容的音色与资源 | 普通旁白优先用配置音色，否则为 `zh_female_vv_uranus_bigtts`；资源 `seed-tts-2.0`；讲述人需匹配配音要求 |

分辨率指**短边**，并取适合编码的偶数尺寸：720p/16:9 为 1280×720；720p/9:16 为 720×1280；2K/4K 的短边分别为 1440/2160。

固定时长必须容纳完整旁白，段间静音不能超过 3 秒。内容与时长冲突时应修改讲稿或延长时间，不会截断朗读。风格参数控制新生成素材和材质；把已上传插画变成真人图片，需要额外的重绘步骤。

| 代码 | 语言 | 代码 | 语言 |
| --- | --- | --- | --- |
| `zh` | 中文 | `ja` | 日语 |
| `ko` | 韩语 | `th` | 泰语 |
| `id` | 印尼语 | `vi` | 越南语 |
| `ms` | 马来语 | `fil` | 菲律宾语 |
| `en` | 英语 | `de` | 德语 |
| `fr` | 法语 | `pt-BR` | 巴西葡萄牙语 |
| `pt-PT` | 欧洲葡萄牙语 | `es` | 西班牙语 |
| `it` | 意大利语 | `ru` | 俄语 |
| `nl` | 荷兰语 | `pl` | 波兰语 |
| `tr` | 土耳其语 | `sv` | 瑞典语 |
| `fi` | 芬兰语 | `da` | 丹麦语 |
| `no` | 挪威语 | `cs` | 捷克语 |
| `hu` | 匈牙利语 | `el` | 希腊语 |
| `ro` | 罗马尼亚语 | `ar` | 阿拉伯语 |
| `hi` | 印地语 | | |

配置接受全部 29 种语言；实际配音取决于提供方、音色及账号权限。尚未逐一验证全部语言、复杂手写识别，以及所有学科/风格/分辨率组合。

## 模型与凭证

内部 API 默认：规划和视觉为 `deepseek-v4-1-flash-261214`，生图为 `dola-seedream-5-0-flash-26091`，旁白为 `seed-audio-1.5`，推理强度为 `high`。优先级为命令行参数、进程环境变量、工作目录 `.env`、默认值。视觉模型独立配置，不会随文本模型自动切换。

使用 `--llm-model`、`--vision-model`、`--image-model`、`--audio-model` 指定实际可用模型。默认 ModelArk 使用你的 `MODELARK_APIKEY`；其他服务地址使用自身密钥。Harness 模式由宿主工具管理凭证。Skill 不包含 AK/SK 或真实 API Key。

详见[提供方说明](code2video/references/providers.md)、[语音说明](code2video/references/speech.md)和[安全边界](docs/SECURITY.md)。仅统计接口实际返回的 token；接口未返回则记为未知。生成耗时取决于路线、缓存、提供方和本地渲染性能，不承诺固定速度。

## 目录与开发验证

```text
code2video/                  # 完整独立 Skill，唯一运行时源码
  SKILL.md
  references/                # 按需读取的工作流说明
  assets/templates/          # 不含密钥的输入/配置模板
  scripts/runtime/code2video/
scripts/                     # 打包与扫描工具
tests/                       # 回归测试与小型测试输入
docs/                        # 维护、安全与发布验证
code2video.zip               # 当前可导入版本
code2video-package.json      # 归档哈希与脱敏扫描记录
```

```bash
uv sync --group dev
uv run code2video plan --topic "circle area" --level elementary
uv run pytest -q
uv run python scripts/package_code2video.py
```

打包需要 Gitleaks；生成视频时不需要。测试输出、缓存、本地配置和视频项目不进入 Git 或 Skill 压缩包。详见[维护说明](docs/MAINTENANCE.md)及[本次发布验证](docs/VERIFICATION.md)。
