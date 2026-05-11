# 板块情绪流 — A股资金流向视频生成器

使用 AKShare 真实资金流向数据，生成 Bloomberg Terminal × TradingView × 科技电影 HUD 风格的 9:16 竖屏情绪流动可视化视频。

## 项目结构

```
a-share-flow-video/
├── pyproject.toml              # uv 项目配置（Python 依赖）
├── uv.lock                     # 依赖锁定文件
├── src/
│   ├── config.py               # 共享常量（板块配色、视频参数）
│   ├── data_fetcher.py         # 数据层（AKShare 实时/历史、同花顺爬虫）
│   ├── video_generator.py      # Remotion 渲染入口（兼容调度器）
│   ├── remotion_renderer.py    # Python → Remotion 桥接（JSON props + npx）
│   ├── copy_generator.py       # 文案层（模板/AI 小红书文案生成）
│   ├── main.py                 # CLI 入口
│   ├── web_app.py              # Web 入口（FastAPI + 数据对比面板）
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
│       ├── sectors.csv         # 板块资金流向数据
│       └── copy_全天.txt       # 小红书文案
├── output/
│   └── YYYY-MM-DD/
│       └── 全天.mp4            # 9:16 竖屏视频
└── web_config.json             # Web 视频参数配置
```

## 快速开始

### 1. 安装依赖

#### Windows 环境配置

**推荐：使用 uv 管理 Python 依赖**

```powershell
# 方法一：通过 pip 安装（推荐）
pip install uv

# 方法二：通过 winget 安装（PowerShell）
winget install astral-sh.uv

# 方法三：通过 PowerShell 脚本安装
irm https://astral.sh/uv/install.ps1 | iex
```

安装后，在项目根目录执行：

```bash
# 同步 Python 依赖
uv sync

# Remotion 依赖（约 483MB）
cd src/renderer
npm install
cd ../..

# 安装 Playwright 浏览器（同花顺爬虫需要）
cd src/renderer
npx playwright install chromium
cd ../..
```

#### Windows PowerShell

```powershell
# 安装 uv（任选一种方式）
# 方式一：通过 pip
pip install uv

# 方式二：通过 winget
winget install astral-sh.uv

# 方式三：通过 PowerShell 脚本
irm https://astral.sh/uv/install.ps1 | iex

# 同步依赖
uv sync

# Playwright 浏览器
cd src/renderer
npx playwright install chromium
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

# Playwright 浏览器
cd src/renderer
npx playwright install chromium
cd ../..
```

> **注意**：
> - 首次运行 `uv sync` 会自动创建虚拟环境并安装依赖，后续无需手动激活。
> - 如果跳过 Playwright 安装，数据获取会自动降级到 AKShare（推荐配置）。

### 2. 启动 Web 界面（推荐）

```bash
uv run python src/web_app.py
# 浏览器打开 http://localhost:8004
```

### 3. 命令行生成视频

```bash
# 当天数据
uv run python src/main.py

# 指定日期
uv run python src/main.py 2026-05-07

# AI 模式（需设置 OPENAI_API_KEY）
OPENAI_API_KEY=sk-xxx uv run python src/main.py --ai 2026-05-07
```

### 4. 输出内容

以 2026-05-07 为例：

| 输出 | 路径 | 说明 |
|---|---|---|
| 全天视频 | `output/2026-05-07/全天.mp4` | 9:16 竖屏，1080×1920，30fps，10s |
| 板块数据 | `data/2026-05-07/sectors.csv` | 板块资金流向 |
| 全天文案 | `data/2026-05-07/copy_全天.txt` | 小红书风格分析文案 |

## 视频效果

- **尺寸**：1080×1920 (9:16 竖屏)
- **时长**：10 秒
- **帧率**：30fps
- **渲染引擎**：Remotion (React + TypeScript + SVG)
- **视觉风格**：Bloomberg Terminal / 深蓝黑 HUD / 柔和霓虹曲线

### 核心设计

| 元素 | 说明 |
|---|---|
| **背景** | 深蓝黑渐变 + HUD 科技网格 + 雷达扫描弧线 + 中央辉光 |
| **曲线** | SVG 二次贝塞尔插值，三层渲染（外发光/内发光/主线） |
| **主线识别** | 主力资金净流入绝对值最大的板块自动增强发光、加粗线条、放大标签 |
| **排行榜** | 右侧 TOP10 逐行显现，绿涨红跌，等宽数字排版 |
| **事件通知** | Bloomberg 风格底部弹出（开盘/最强/最弱/收盘） |
| **粒子系统** | 80 粒子上浮，确定性种子随机，600 帧循环 |
| **动画缓动** | 三次缓入缓出，曲线实时生长 |

## 数据获取

脚本按以下优先级获取板块资金流向数据：

1. **本地缓存**：`data/YYYY-MM-DD/sectors.csv` → 直接加载
2. **当天实时**：AKShare `stock_fund_flow_concept(symbol="即时")` 接口
3. **历史日期**：逐板块调用 `stock_concept_fund_flow_hist` 历史接口
4. **同花顺爬虫**：Playwright 抓取 `data.10jqka.com.cn` 作为对比来源

### 数据对比验证

Web 界面提供数据对比功能，可从多个来源交叉验证板块主力资金净流入数据：

- 缓存数据 / AKShare 实时 / 同花顺爬虫 逐板块对比
- 一键替换任意来源数值
- 手动输入自定义值（600ms 防抖自动保存）

## Web 界面

启动后访问 `http://localhost:8000`：

| 面板 | 功能 |
|---|---|
| **数据** | 选择日期拉取数据、板块资金流向表格、搜索过滤 |
| **生成** | 选择日期/文案模式，触发视频 + 文案生成 |
| **预览** | 查看已生成视频、模板/AI 文案 |
| **配置** | OpenAI API Key、视频参数（帧率/时长/分辨率） |

## 文案生成

| 模式 | 说明 |
|---|---|
| **模板** | 规则模板，基于数据统计自动生成 |
| **AI** | 调用 LLM API 生成（需设置 `OPENAI_API_KEY`） |

环境变量配置：

```bash
export OPENAI_API_KEY=sk-xxx
export OPENAI_BASE_URL=https://api.openai.com/v1  # 可选，兼容其他 API
export AI_MODEL=gpt-4o-mini                        # 可选
```

AI 文案保存为 `copy_ai_全天.txt`，模板文案保存为 `copy_全天.txt`，两者共存不覆盖。

## 配置

### 视频参数（`src/config.py`）

```python
FPS = 30          # 帧率
DURATION = 10     # 视频时长（秒）
WIDTH = 1080      # 宽度
HEIGHT = 1920     # 高度
```

### 板块配色

颜色在 `src/remotion_renderer.py` 定义，传递给 Remotion 组件渲染。使用低饱和霓虹色系。

### Web 视频参数（`web_config.json`）

在 Web 配置页面或直接编辑 `web_config.json` 调整帧率/时长/分辨率。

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
render_video(sectors_info, date_str, output_path, fps=30, duration=10)
```

等价 CLI：

```bash
cd src/renderer
npx remotion render src/index.ts BloombergVideo out.mp4 \
  --props='{"dateStr":"2026-05-11",...}' --overwrite
```

## 依赖管理

```bash
uv sync                           # 同步 Python 依赖
uv add package-name               # 添加 Python 依赖
cd src/renderer && npm install    # 安装前端依赖
```

## 数据来源

- **AKShare**：开源财经数据接口库
- **东方财富 / 同花顺**：概念板块资金流向数据

## License

MIT License
