# 网易云音乐歌单管理工具 (NetEase Playlist Manager)

基于开源项目 [`NeteaseCloudMusicApi`](https://github.com/Binaryify/NeteaseCloudMusicApi) 的轻量级 Python 自动化脚本集，用于解决网易云官方客户端无法按年份批量整理歌单、无法按语种/方言自动分类以及难以筛选无版权曲目的痛点。

## ✨ 核心功能

- **📅 按添加年份自动拆分歌单 (`split_by_year.py`)**
  - 读取原歌单中每首歌曲的收藏时间戳，自动创建对应年份的新歌单（如 `年度歌单-2023`），并保持与原歌单一致的添加时间顺序批量导入。
- **🌐 按语种与中文方言自动分类 (`split_by_language.py`)**
  - 结合歌名、专辑标签与歌词文本特征，自动识别 **中文（细分国语、粤语、其他方言如闽南语/川渝/吴语等）**、**英语及欧美**、**日语**、**韩语** 及 **纯音乐/未知**，并生成对应的独立歌单。
- **🩶 仅保留灰色无版权歌曲 (`keep_only_grey.py`)**
  - 自动扫描歌单中的曲目权限状态，安全移除可正常播放的有版权歌曲，仅保留因版权下架变灰（`st < 0`）的曲目以便后续找回资源。内置 `DRY_RUN` 预览保护开关，防止误删。

## 📂 项目结构

```text
netease-playlist-manager/
├── split_by_year.py         # 按添加年份拆分歌单
├── split_by_language.py     # 按语种及方言细分拆分歌单
├── keep_only_grey.py        # 清理正常歌曲、仅保留灰色无版权歌曲
├── config.example.py        # 配置文件模板
├── requirements.txt         # Python 依赖列表
├── .gitignore               # Git 忽略规则（防止敏感 Cookie 泄露）
└── README.md                # 项目说明文档
```

## 🛠️ 环境准备

1. **安装运行环境**：确保本地已安装 **Node.js**（用于运行 API 服务）和 **Python 3.7+**。
2. **启动本地 API 服务**：
   打开终端运行以下命令（保持该终端窗口在后台运行）：
   ```bash
   npx NeteaseCloudMusicApi@latest
   ```
   服务默认启动在 `http://localhost:3000`。

## 🚀 快速开始

### 1. 克隆项目并安装依赖

```bash
git clone https://github.com/你的用户名/netease-playlist-manager.git
cd netease-playlist-manager
pip install -r requirements.txt
```

### 2. 配置个人参数

将 `config.example.py` 复制并重命名为 `config.py`：

```bash
# Windows PowerShell
Copy-Item config.example.py config.py

# macOS / Linux
cp config.example.py config.py
```

打开 `config.py`，填写以下必填项：
- **`PLAYLIST_ID`**：在网页版网易云音乐打开目标歌单，浏览器地址栏 `id=` 后面的数字。
- **`MUSIC_U`**：在网页版登录网易云音乐后，按 `F12` 打开开发者工具 -> **Application（应用）** -> **Cookies** -> `https://music.163.com`，复制名为 `MUSIC_U` 的值。

### 3. 运行脚本

```bash
# 1. 按添加年份拆分歌单
python split_by_year.py

# 2. 按语种（含国语/粤语/其他方言）拆分歌单
python split_by_language.py

# 3. 仅保留灰色无版权歌曲（默认开启 DRY_RUN=True 预览模式）
python keep_only_grey.py
```

> **关于清理脚本的安全提示**：`keep_only_grey.py` 默认开启 `DRY_RUN = True`（仅统计并打印预览列表，不会实际修改歌单）。确认统计数量无误后，将 `config.py` 中的 `DRY_RUN` 改为 `False` 再运行即可执行正式清理。

## ⚠️ 注意事项与免责声明

- **账号安全**：`config.py` 已被加入 `.gitignore`，请勿手动将其上传至公开代码仓库，以免泄露个人登录凭证。
- **风控限制**：脚本已内置分批添加与请求延时机制，请勿将 `BATCH_SIZE` 调得过大或高频并发运行，以免触发平台接口频率限制。
- **声明**：本项目仅用于个人歌单数据整理与技术学习交流，所有接口能力均依赖开源社区项目 `NeteaseCloudMusicApi`。