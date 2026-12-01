<div align="center">

<img src="docs/banner.png" alt="B站音游搬运助手" width="100%">

<h1>B站音游搬运助手</h1>

**把 YouTube 上的音游视频搬到 B 站：下载 → 翻译 → 上传 → 排队，一条龙**

[![Release](https://img.shields.io/badge/Release-v1.0-2ea043?style=for-the-badge&logo=github&logoColor=white)](https://github.com/Qianxuan0222/bili-mover/releases/tag/v1.0)
[![Download](https://img.shields.io/badge/⬇%20下载%20exe-2ea043?style=for-the-badge)](https://github.com/Qianxuan0222/bili-mover/releases/download/v1.0/bili-mover-v1.0.exe)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![PySide6](https://img.shields.io/badge/PySide6-6.12-41CD52?style=for-the-badge&logo=qt&logoColor=white)](https://doc.qt.io/qtforpython/)
[![Windows](https://img.shields.io/badge/Windows-10%20%2F%2011-0078D4?style=for-the-badge&logo=windows&logoColor=white)](#)
[![Only for study](https://img.shields.io/badge/仅供学习-自用-f0a020?style=for-the-badge)](#)

<sub>📦 单文件 exe · 免安装 Python · 数据全部本地</sub>

</div>

---

<img src="docs/features.png" alt="核心能力" width="100%">

## ✨ 为什么用它

| | 能力 | 你会得到什么 |
| :--: | --- | --- |
| 🎯 | **按频道批量搬运** | 拉取频道**全部**视频，自动补上发布时间，已搬运的自动跳过 |
| 🧠 | **可靠的去重** | 翻完 B 站投稿所有页 + 简介里的 YouTube 链接 + 本地记录，三重判断 |
| 🕒 | **只看最近 7 天** | 「检查更新」只报 7 天内的新视频，不翻旧账 |
| 🗂️ | **卡片式任务队列** | 开始 / 暂停 / 停止 / 立即继续，每条都有实时进度 |
| 🚦 | **限流保护** | 遇到「投稿过于频繁」自动暂停等待，重试同一条；批量时停下本轮 |
| 💾 | **断点续传** | 上传失败保留视频，重试直接复用，不重复下载 |
| 🌐 | **标题/简介翻译** | 支持 DeepSeek 等 LLM 与免费引擎；简介按 UTF-8 字节安全截断 |
| 📚 | **合集自动归档** | 顶部选好合集，新视频默认进合集（手动改过的行不会被覆盖） |
| 🪵 | **分级日志** | 彩色分级、可拖拽放大，同时写入 `data/logs/` |
| 🛡️ | **不闪退** | 界面回调异常拦截 + 崩溃日志，出错只记录不退出 |

---

## 🎬 三步上手

<div align="center">
<img src="docs/demo.gif" alt="三步上手" width="860">
</div>

---

## 🖥️ 界面巡览

<div align="center">
<img src="docs/tour.gif" alt="页面巡览" width="820">
</div>

<table>
<tr>
<td width="50%"><img src="docs/screenshot-channel.png" alt="按频道搬运"><br><sub><b>按频道搬运</b>：发布时间 · 合集 · 勾选</sub></td>
<td width="50%"><img src="docs/screenshot-queue.png" alt="任务队列"><br><sub><b>任务队列</b>：卡片进度 · 暂停/继续</sub></td>
</tr>
<tr>
<td width="50%"><img src="docs/screenshot-check.png" alt="检查更新"><br><sub><b>检查更新</b>：只查最近 7 天</sub></td>
<td width="50%"><img src="docs/screenshot-settings.png" alt="设置"><br><sub><b>设置</b>：代理 / 画质 / 翻译 / 间隔</sub></td>
</tr>
<tr>
<td colspan="2" align="center"><img src="docs/screenshot-log.png" alt="日志" width="92%"><br><sub><b>分级日志</b>：每一步都看得见</sub></td>
</tr>
</table>

---

## 🚀 快速开始

<table>
<tr><td>

**① 下载**

到 [Releases](https://github.com/Qianxuan0222/bili-mover/releases) 下载 `bili-mover-v1.0.exe`

**② 运行**

双击即可；程序目录会自动生成 `config.json` 与 `data/`

**③ 登录**

右上角扫码登录 B 站；确认 YouTube cookies 可用

**④ 搬运**

「按频道搬运」→ 选频道 → 勾选视频 → 「搬运选中项 →」

</td><td>

> ⚠️ **首次运行**若被 Windows 拦截，选择「仍要运行」即可（程序未签名）。
>
> 🧩 **依赖**：Windows 10/11 x64；需要本地代理访问 YouTube。
>
> 🗃️ **数据位置**：`config.json`、`data/login.json`、`data/records.json`、`data/videos/`、`data/logs/`

</td></tr>
</table>

---

## ⚙️ 常用设置

| 设置项 | 作用 | 推荐值 |
| --- | --- | --- |
| `proxy` | 下载 YouTube 的本地代理 | `http://127.0.0.1:7897` |
| `quality` | 画质 | `hd` / `fhd` / `best` |
| `desc_mode` | 简介内容 | `both`（译文 + 原文） |
| `copyright` | 投稿类型 | `reprint`（转载，自动附原链接） |
| `collection` | 默认合集 | 留空则不加 |
| `upload_interval` | 两条上传间隔（秒） | `60` 起，防限流 |
| `rate_limit_pause_sec` | 限流后等待（秒） | `1800`～`3600` |
| `tags` | 默认标签 | `["音游"]` |
| `translate.llm_key` | 翻译 API Key | 只存本机 |

---

## 🧱 从源码运行 / 打包

```bash
python -m pip install PySide6-Essentials==6.12.0 yt-dlp imageio-ffmpeg \
  bilibili-api-python requests aiohttp beautifulsoup4 qrcode Pillow pyinstaller

python src/app.py          # 直接运行
cd src && python build.py  # 打包，产物在 src/dist/
```

<details>
<summary>📁 目录结构</summary>

```
src/
├─ app.py            界面（PySide6）
├─ widgets.py        自定义控件
├─ style.py          样式表
├─ build.py          PyInstaller 打包
├─ extract_icon.py   从 exe 提取图标
├─ mover/            业务核心
│  ├─ bili.py        B 站登录 / 上传 / 合集 / 已投稿识别
│  ├─ youtube.py     yt-dlp 封装、频道列表、发布时间
│  ├─ pipeline.py    下载 / 上传 / 检查更新流程
│  ├─ translate.py   标题简介翻译
│  ├─ records.py     搬运记录
│  └─ config.py      配置读写
└─ tests/            离屏测试
```

</details>

---

## 🔒 隐私

- 仓库**不含**任何账号凭据：B 站 / YouTube cookies、登录态、API Key、搬运记录都只在你的电脑上
- `config.json`、`cookies.txt`、`data/` 已被 `.gitignore` 排除
- 程序只与本机代理、youtube.com、bilibili.com 通信，**无遥测**

---

## ❓ 常见问题

<details>
<summary><b>提示「投稿过于频繁」怎么办？</b></summary>

等 30 分钟～24 小时再传。已下载的视频会留在 `data/videos`，重试不会重新下载；
把「限流后自动等待」调到 1800～3600 秒更稳。
</details>

<details>
<summary><b>报错 21010「描述信息不合法」？</b></summary>

简介超过 B 站 2000 字节限制。v1.0 会按 UTF-8 字节截断并保留转载信息，更新即可。
</details>

<details>
<summary><b>检查更新只显示几条？</b></summary>

只查最近 7 天且排除已搬运。想看更多请用「按频道搬运」拉全量。
</details>

<details>
<summary><b>视频文件占空间吗？</b></summary>

上传成功后会删除；失败或中断会保留以便续传，可在设置里改为一直保留。
</details>

---

## 📝 更新日志

<details open>
<summary><b>v1.0</b></summary>

- 🎯 按频道全量拉取 + 发布时间 + 默认合集
- 🧠 已搬运检测翻完所有页，兼容旧版误记
- 🕒 检查更新只查最近 7 天
- 🗂️ 任务队列状态机重做，卡片式进度
- 🚦 限流自动暂停重试、断点续传
- 🌐 简介按 UTF-8 字节截断（修复 21010）
- 🛡️ 线程安全日志 + 崩溃日志 + 界面异常拦截

</details>

---

<div align="center">
<sub>仅供个人学习与自用 · 搬运内容请遵守 B 站与 YouTube 规则，注明原作者与原链接</sub>
</div>
