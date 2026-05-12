# 板块情绪流 — A股资金流向视频生成器

使用东方财富真实资金流向数据，生成 Bloomberg Terminal × TradingView × 科技电影 HUD 风格的 9:16 竖屏情绪流动可视化视频。

## 项目结构

```
a-share-flow-video/
├── pyproject.toml              # uv 项目配置（Python 依赖）
├── uv.lock                     # 依赖锁定文件
├── src/
│   ├── config.py               # 共享常量（视频参数、AI 配置）
│   ├── data_fetcher.py         # 数据层（curl_cffi 东方财富 H5 API）
│   ├── video_generator.py      # Remotion 渲染入口（兼容调度器）
│   ├── remotion_renderer.py    # Python → Remotion 桥接（JSON props + npx）
│   ├── copy_generator.py       # 文案层（模板/AI 小红书文案生成）
│   ├── main.py                 # CLI 入口
│   ├── web_app.py              # Web 入口（FastAPI + SSE 流式响应）
│   ├── scheduler.py            # 定时调度器
│   ├── renderer/               # Remotion 前端项目
│   │   ├── package.json
│   │   ├── tsconfig.json
│   │   └── src/
│   │       ├── index.ts        # Remotion 入口
│   │       ├── Root.tsx        # Composition 注册
│   │       ├── BloombergVideo.tsx  # 主组合组件
│   │       ├── Background.tsx      # HUD 网格 + 雷达扫描 + 辉光背景
│   │       ├── Header.tsx          # 日期 + 渐变标题
│   │       ├── Chart.tsx           # SVG 曲线图表 + 主线识别
│   │       ├── RankingPanel.tsx    # 右侧 TOP10 排行榜
│   │       ├── Events.tsx          # Bloomberg 风格事件通知
│   │       ├── Particles.tsx       # 80 粒子循环上浮
│   │       └── types.ts
│   └── templates/
│       └── index.html          # Web 前端页面
├── data/
│   └── YYYY-MM-DD/
│       ├── sectors.csv         # 行业板块资金流向数据
│       └── sectors_concept.csv # 概念板块资金流向数据
├── output/
│   └── YYYY-MM-DD/
│       ├── 全天.mp4            # 行业板块 9:16 竖屏视频
│       ├── 全天_tv.mp4         # 行业板块 16:9 横屏视频
│       └── 全天_concept.mp4    # 概念板块 9:16 竖屏视频
└── .env                        # AI API 配置（OPENAI_API_KEY 等）
```

## 快速开始

### 1. 安装依赖

#### Windows 环境配置

**推荐：使用 uv 管理 Python 依赖**

```powershell
# 安装 uv（任选一种方式）
pip install uv
# 或
winget install astral-sh.uv
# 或
irm https://astral.sh/uv/install.ps1 | iex
```

安装后，在项目根目录执行：

```bash
# 同步 Python 依赖
uv sync

# Remotion 依赖
cd src/renderer
npm install
cd ../..
```

#### macOS / Linux Terminal

```bash
# 安装 uv
curl -LsSf https://astral.sh/uv/install.sh | sh
# 或通过 Homebrew
brew install uv

# 同步依赖
uv sync

# Remotion 依赖
cd src/renderer && npm install && cd ../..
```

> **注意**：
> - 首次运行 `uv sync` 会自动创建虚拟环境并安装依赖
> - 数据获取使用 `curl_cffi`，无需安装 Playwright 浏览器

### 2. 启动 Web 界面（推荐）

```bash
uv run python src/web_app.py
# 浏览器打开 http://localhost:8084
```

### 3. 命令行生成视频

```bash
# 当天数据
uv run python src/main.py

# 指定日期（使用缓存数据）
uv run python src/main.py 2026-05-12
```

### 4. 输出内容

以 2026-05-12 为例：

| 输出 | 路径 | 说明 |
|---|---|---|
| 行业视频 (9:16) | `output/2026-05-12/全天.mp4` | 竖屏，1080×1920，30fps |
| 行业视频 (16:9) | `output/2026-05-12/全天_tv.mp4` | 横屏，1920×1080，30fps |
| 概念视频 (9:16) | `output/2026-05-12/全天_concept.mp4` | 竖屏，1080×1920，30fps |
| 行业数据 | `data/2026-05-12/sectors.csv` | 行业板块资金流向 |
| 概念数据 | `data/2026-05-12/sectors_concept.csv` | 概念板块资金流向 |

## 视频效果

- **尺寸**：1080×1920 (9:16 竖屏) / 1920×1080 (16:9 横屏)
- **时长**：30 秒
- **帧率**：30fps
- **渲染引擎**：Remotion (React + TypeScript + SVG)
- **视觉风格**：Bloomberg Terminal / 深蓝黑 HUD / 柔和霓虹曲线

### 核心设计

| 元素 | 说明 |
|---|---|
| **背景** | 深蓝黑渐变 + HUD 科技网格 + 雷达扫描弧线 + 中央辉光 |
| **曲线** | SVG 二次贝塞尔插值，三层渲染（外发光/内发光/主线） |
| **主线识别** | 主力资金净流入绝对值最大的板块自动增强发光、加粗线条、放大标签 |
| **排行榜** | 右侧双组 TOP10（净流入↑ + 净流出↓）逐行显现 |
| **事件通知** | Bloomberg 风格底部弹出（开盘/主线确认/午后拉升/尾盘加速） |
| **粒子系统** | 80 粒子上浮，确定性种子随机，600 帧循环 |
| **动画缓动** | 三次缓入缓出，曲线实时生长 |

## 数据获取

脚本按以下优先级获取板块资金流向数据：

1. **本地缓存**：`data/YYYY-MM-DD/sectors.csv` → 直接加载
2. **东方财富 H5 API**：`curl_cffi` 模拟 Chrome TLS 指纹请求 `emdatah5.eastmoney.com/dc/ZJLX/getZDYLBData`
3. **历史日期**：仅支持缓存数据，东方财富 API 仅提供实时数据

### 数据源说明

| 来源 | 类型 | 字段 | 说明 |
|---|---|---|---|
| 东方财富 H5 | 行业/概念 | f62 (主力净流入) | 使用 curl_cffi 绕过 WAF，稳定可靠 |

### Web API 接口

| 端点 | 方法 | 说明 |
|---|---|---|
| `/api/fetch` | POST | 拉取板块数据（支持 `force=true` 跳过缓存） |
| `/api/generate` | POST | 生成视频 + 文案（SSE 流式进度） |
| `/api/dates` | GET | 获取所有可用日期列表 |
| `/api/data/{date}` | GET | 获取指定日期板块数据 |
| `/api/config` | GET/POST | AI 配置读写 |
| `/api/optimize-copy` | POST | 重新生成 AI 文案 |
| `/api/scheduler` | GET/POST | 调度器状态/配置 |
| `/api/scheduler/run-now` | POST | 手动触发立即执行 |

## Web 界面

启动后访问 `http://localhost:8084`：

| 面板 | 功能 |
|---|---|
| **数据** | 选择日期拉取数据、板块资金流向表格、搜索过滤 |
| **生成** | 选择日期/板块类型/文案模式，触发视频 + 文案生成 |
| **预览** | 查看已生成视频、模板/AI 文案 |
| **配置** | OpenAI API Key、调度器设置 |

## 文案生成

| 模式 | 说明 |
|---|---|
| **模板** | 规则模板，基于数据统计自动生成 |
| **AI** | 调用 LLM API 生成（需设置 `OPENAI_API_KEY`） |

环境变量配置（`.env`）：

```bash
OPENAI_API_KEY=sk-xxx
OPENAI_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
AI_MODEL=qwen3.6-plus
```

## 配置

### 视频参数（`src/config.py`）

```python
WIDTH, HEIGHT = 2160, 3840  # 4K 竖屏 9:16
FPS = 60                     # 帧率
```

### 板块配色

颜色在 `src/data_fetcher.py` 的 `COLOR_PALETTE` 定义，使用低饱和霓虹色系。

### 指定板块列表

在 `src/data_fetcher.py` 中定义 `TARGET_INDUSTRIES` 和 `TARGET_CONCEPTS`，不足 `MIN_SECTOR_COUNT`（默认 20）时自动补充热门板块。

## 渲染管线

```
Python (sectors_info) 
  → JSON props via --props 
  → Remotion getInputProps() 
  → BloombergVideo.tsx → 各组件
  → SVG → H.264 MP4
```

调用方式：

```python
from remotion_renderer import render_video
render_video(sectors_info, date_str, output_path, 
             sector_type="industry", events=events, format="mobile")
```

等价 CLI：

```bash
cd src/renderer
npx remotion render src/index.ts BloombergVideo out.mp4 \
  --props='{"dateStr":"2026-05-12",...}' --overwrite
```

> **Windows 注意**：Remotion 需要本地 Chrome 浏览器，会自动检测 `C:\Program Files\Google\Chrome\Application\chrome.exe`，避免下载 Chrome Headless Shell 被墙。

## 依赖管理

```bash
uv sync                           # 同步 Python 依赖
uv add package-name               # 添加 Python 依赖
cd src/renderer && npm install    # 安装前端依赖
```

## 数据来源

- **东方财富 H5 API**：`emdatah5.eastmoney.com/dc/ZJLX/getZDYLBData`，行业/概念板块主力净流入（f62）
- **curl_cffi**：模拟 Chrome TLS 指纹，绕过 WAF 拦截，解决 ECONNRESET 问题

## License

MIT License
