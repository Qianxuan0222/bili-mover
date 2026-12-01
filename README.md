# B站音游搬运助手（回家版）

把 B 站上搬运韩国音游玩家 YouTube 视频的流程做成一件事：**下载 → 翻译标题/简介 → 上传 B 站**。
本项目是原版软件的升级版（同名同图标），只重写了界面与任务调度，业务逻辑保持一致。

## 功能

- **按频道搬运**：拉取频道全部视频，标注发布时间；顶部「合集」可一键默认应用到所有行（手动改过的行不会被覆盖）
- **已搬运检测**：翻完 B 站投稿所有页，从简介里识别 YouTube 链接；并兼容旧版误记的失败记录
- **检查频道更新**：只检查最近 7 天的新视频，并排除已搬运的
- **任务队列**：开始 / 暂停 / 停止 / 立即继续，卡片显示实时进度与状态
- **限流处理**：B 站提示投稿过于频繁时自动暂停等待并重试；频道批量遇到限流会停止本轮
- **断点续传**：上传失败时保留本地视频，重试直接复用，不再重新下载
- **简介按字节截断**：B 站简介限制 2000 字节，自动按 UTF-8 字节截断并保留转载信息
- **日志**：可拖拽查看、按级别着色，同时写入 `data/logs/`
- **稳定性**：界面回调异常拦截 + 崩溃日志 `data/crash.log`，出错不会让程序退出

## 目录结构

```
B站音游搬运助手.exe     打包好的程序
icon.ico                程序图标
src/
  app.py                界面（PySide6）
  widgets.py            自定义控件
  style.py              样式表
  build.py              PyInstaller 打包脚本
  extract_icon.py       从 exe 提取图标
  mover/                业务核心
    bili.py             B 站登录 / 上传 / 合集 / 已投稿识别
    youtube.py          yt-dlp 封装、频道列表、发布时间
    pipeline.py         下载 / 上传 / 检查更新流程
    translate.py        标题简介翻译
    records.py          搬运记录
    config.py           本地配置读写
  tests/                离屏测试
```

## 运行

直接双击 `B站音游搬运助手.exe`。首次运行会在程序目录生成：

- `config.json`：设置（代理、画质、合集、翻译引擎等）
- `data/login.json`：B 站登录态
- `data/records.json`：搬运记录
- `data/videos/`：下载缓存（上传成功后自动删除）
- `data/logs/`、`data/crash.log`：日志

## 从源码打包

```bash
python -m pip install PySide6-Essentials==6.12.0 yt-dlp imageio-ffmpeg bilibili-api-python requests aiohttp beautifulsoup4 qrcode Pillow pyinstaller
cd src
python build.py
```

`build.py` 会用 `icon.ico` 作为程序图标，产物在 `src/dist/` 下。

## 测试

```bash
cd src
QT_QPA_PLATFORM=offscreen python -m pytest tests -q
```

## 隐私说明

仓库**不包含**任何账号凭据：B 站 cookies / 登录态、YouTube cookies、翻译 API Key、
搬运记录、日志都只保存在本机，并已被 `.gitignore` 排除。
`config.json` 里的密钥与 cookies 只存在本地运行时目录，不会随代码提交。

## 免责声明

仅供个人学习与自用。搬运内容请遵守 B 站与 YouTube 的相关规则，注明原作者与原视频链接。
