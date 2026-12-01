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

## 📖 详细教程（第一次用请照着做）

### 0. 准备

- Windows 10 / 11（64 位）
- 一个能访问 YouTube 的代理（Clash / v2ray 等），记下本地端口
- 一个 B 站账号
- 可选：YouTube cookies（没有也能用，但遇到「Sign in to confirm」时需要）

### 1. 下载与启动

1. 到 [Releases](https://github.com/Qianxuan0222/bili-mover/releases) 下载 `bili-mover-v1.0.exe`
2. 放进一个**空文件夹**（例如 `D:\搬运助手`），双击运行
3. 首次启动会在同目录生成 `config.json` 和 `data/`
4. 如果 Windows 弹出「已保护你的电脑」→ 更多信息 → **仍要运行**

> 程序是单文件，不需要安装 Python，也不会写注册表。

### 2. 配置代理（Clash / v2ray）

程序下载 YouTube 时会走你填的代理；**上传 B 站不走代理**（本机直连）。分三种情况：

**情况 A：Clash 开了「系统代理」**（最常见）

1. 打开 Clash，看首页或设置里的「混合端口 / HTTP 端口」，常见是 `7897`
2. 程序「设置」→ `proxy` 填 `http://127.0.0.1:7897` → 保存

**情况 B：Clash 开了「TUN 模式」**

- TUN 会把全局流量接管，**`proxy` 可以留空**，程序会自动走系统网络
- 如果留空后拉不到列表，再填 `http://127.0.0.1:7897` 试试

**情况 C：v2rayN / 其他客户端**

- 填它提供的本地端口，例如 `http://127.0.0.1:10809` 或 `socks5://127.0.0.1:10808`

**怎么确认配好了**：保存后去「检查更新」点「立即检查」，能列出视频就说明通了；也可以先在浏览器打开 youtube.com 确认能访问。

### 3. 导出 YouTube cookies（详细）

**为什么要**：YouTube 对匿名请求有限制，出现 `Sign in to confirm you're not a bot`、下载 403、或频道列表拉不全时，就需要登录态。

**方式 A：程序内从 Edge 导出（最简单）**

1. 用 Edge 打开 youtube.com 并登录，确认能正常看视频
2. **完全退出 Edge**（任务管理器里结束所有 `msedge.exe`，右下角托盘也要退）
3. 程序「设置」→ 点「从 Edge 导出 cookies.txt」
4. 导出成功后会自动填好 `yt_cookies_file`（默认在程序目录的 `cookies.txt`）
5. 如果提示读取失败，通常是 Edge 没退干净，再关一次重试

**方式 B：浏览器扩展导出（Chrome / Edge 都行）**

1. 在扩展商店安装 **Get cookies.txt LOCALLY**
2. 打开 youtube.com 并登录 → 点扩展图标 → Export → 保存
3. 把文件重命名为 `cookies.txt`，放到程序目录（例如 `D:\搬运助手\cookies.txt`）
4. 「设置」→ `yt_cookies_file` 填**绝对路径**，如 `D:\搬运助手\cookies.txt`

**什么时候要重新导出**：cookies 一般能管几个月；下载突然报 403 / `Sign in to confirm` 就是失效了，重新导出覆盖即可。

> 🔒 cookies 等于你的 YouTube 登录态，别发给别人；程序只在本地读取，不会上传。

### 4. 登录 B 站

1. 点右上角「登录」，用 **B 站 App 扫码**
2. 成功后右上角会显示昵称和等级
3. 登录态存在 `data/login.json`，只在你的电脑上

### 5. 设置项逐条说明

| 设置 | 含义 | 怎么填 |
| --- | --- | --- |
| `proxy` | 下载 YouTube 走的代理 | `http://127.0.0.1:7897` |
| `quality` | 画质 | `hd`（1080p）/ `fhd`（更高）/ `best` |
| `desc_mode` | 简介模式 | `both` 译文+原文（推荐）/ `original` 仅原文 / `translate` 仅译文 |
| `copyright` | 投稿类型 | `reprint` 转载（会附原视频链接）/ `original` 自制 |
| `collection` | 默认合集 | 填合集名；留空则不加合集 |
| `collection_create` | 合集不存在时自动创建 | 勾选即可 |
| `upload_interval` | 两条上传间隔（秒） | 60 起，防限流 |
| `rate_limit_pause_sec` | 被限流后等待（秒） | 1800～3600 |
| `tags` | 默认标签 | 如 `音游`，多个用逗号 |
| `translate.engine` | 翻译引擎 | `auto` / `llm`（DeepSeek 等）/ `google` |
| `translate.llm_key` | 翻译 Key | 只存本机，不会上传 |
| `only_self` | 仅自己可见 | 想先私密投稿再公开就勾 |
| `delay_hours` | 定时发布 | 0 = 立即 |
| `keep_files` | 上传后保留视频 | 默认删除；想留就勾 |
| `max_new_per_channel` | 自动搬运时每频道最多几条 | 默认 5 |

### 5.1 配置翻译（DeepSeek API / 免费引擎）

翻译是可选的：不想要中文标题/简介，把 `desc_mode` 设为 `original` 即可，不用配任何 Key。

**先选引擎**（`translate.engine`）：

| 取值 | 说明 | 需要 Key |
| --- | --- | --- |
| `auto` | 优先用 LLM，失败自动回退免费引擎（推荐） | 可选 |
| `llm` | 只用 LLM（DeepSeek 等） | 必须 |
| `google` / `mymemory` | 免费机器翻译，质量一般、可能限速 | 不需要 |

**配置 DeepSeek（推荐，便宜且中文自然）**

1. 打开 https://platform.deepseek.com 注册并登录
2. 在「充值」里充一点钱（按量计费，翻译一条视频的标题+简介通常只要几分钱）
3. 左侧「API keys」→「创建 API key」→ 复制以 `sk-` 开头的字符串（**只显示一次**）
4. 回到程序「设置」：
   - `translate.engine` = `llm`（或 `auto`）
   - `translate.llm_api` = `https://api.deepseek.com/v1`
   - `translate.llm_model` = `deepseek-chat`
   - `translate.llm_key` = 你复制的 `sk-...`
5. 保存后去「单个搬运」抓一条视频测试，标题变中文就说明通了

**用其他兼容 OpenAI 的服务**（硅基流动、OpenRouter、本机 Ollama 等）

- 把 `llm_api` 换成对应地址（如 `https://api.siliconflow.cn/v1`、`http://127.0.0.1:11434/v1`）
- `llm_model` 换成对方提供的模型名
- `llm_key` 填对方的 Key（本机 Ollama 可随便填）

**常见问题**

| 现象 | 处理 |
| --- | --- |
| 标题没翻译 | 检查 engine 是否为 `llm`/`auto`，Key 是否填对、是否欠费 |
| 报 401 / invalid key | Key 复制不完整或已删除，重新生成 |
| 报 429 | 频率限制，等一会或换引擎 |
| 翻译很慢 | 网络问题，给翻译请求也走代理（部分版本支持 `translate.proxy`） |

> 🔒 API Key 只存在本机 `config.json`，不会写进日志、也不会进 Git 仓库。

### 6. 单个搬运

1. 「单个搬运」粘贴 YouTube 链接 → 点「抓取」
2. 检查：标题、简介、标签、合集、封面
3. 想先不发布：点「下载（暂不发布）」；想直接传：点「上传到 B 站」
4. 日志区会显示 下载 → 上传 → 提交 的每一步

### 7. 按频道搬运（最常用）

1. 先到「作者频道」添加频道：填**社区名**（会做标题前缀）+ 频道链接（如 `https://www.youtube.com/@xxx`），可加多个，用开关控制启用
2. 回到「按频道搬运」，点频道芯片 → 程序拉取**全部视频**并补全发布时间
3. 已搬运的行显示 `✗ 已搬运`（灰），不能勾选；待搬运显示 `✓ 待搬运`（绿）
4. 顶部「合集」先选好 → 新拉到的行默认都用它（手动改过的行不会被覆盖）
5. 筛选（全部 / 待搬运 / 已搬运）→ 勾选需要的行（或用「全选」，只作用于可见且可勾选的行）
6. 点「搬运选中项 →」开始：下载 → 翻译 → 上传 → 加合集 → 清本地文件

> 中断了也不怕：`data/videos` 里已下载的视频会被复用，重试不会重新下载。

### 8. 检查更新

1. 「检查更新」→「立即检查」
2. 程序只查**最近 7 天**，并排除已搬运的
3. 勾选想要的 → 「加入任务队列」或「直接搬运选中项 →」

### 9. 任务队列

- 点「任务队列」打开面板，每条是一个卡片，显示状态和进度
- **开始**：依次处理
- **暂停**：处理完当前这一条后停住
- **立即继续**：被限流等待时跳过剩余等待
- **停止**：清空当前队列运行
- 队列是内存里的，关掉程序就清空；想长期挂着就别关

### 10. 数据位置与备份

| 路径 | 内容 |
| --- | --- |
| `config.json` | 全部设置 |
| `data/login.json` | B 站登录态（别外传） |
| `data/records.json` | 搬运记录（决定哪些算已搬运） |
| `data/chv_dates.json` | 发布时间缓存 |
| `data/videos/` | 下载缓存（成功即删） |
| `data/logs/` | 按天日志 |
| `data/crash.log` | 崩溃日志 |

迁移电脑时，把这几个复制过去即可。

### 11. 故障排查

| 症状 | 原因 | 处理 |
| --- | --- | --- |
| 列表拉不出来 | 代理没配好 | 确认 Clash 端口与 `proxy` 一致 |
| `Sign in to confirm` | YouTube 要登录 | 换 cookies 或换节点 |
| 「投稿过于频繁」 | B 站限流 | 等 30 分钟～24 小时，文件会保留可续传 |
| 21010 描述不合法 | 简介超 2000 字节 | 升级到 v1.0 会自动截断 |
| 网络错误 406 | B 站风控/网络抖动 | 降低上传频率，间隔调到 120 秒以上 |
| 上传成功但没进合集 | 合集名不存在 | 设置里打开「自动创建合集」 |
| 登录失效 | cookies 过期 | 重新扫码登录 |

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
