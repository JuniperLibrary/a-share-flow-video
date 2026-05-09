# A股资金流向动态视频生成器

使用AKShare真实资金流向数据，生成9:16竖屏动态折线图视频，展示A股板块主力资金净流入情况。

**每个日期自动生成 早盘·午盘·全天 三个时段视频 + 配套小红书文案**

## 项目结构

```
a-share-flow-video/
├── pyproject.toml            # uv 项目配置
├── uv.lock                   # 依赖锁定文件
├── src/
│   ├── config.py             # 共享常量（配色、视频参数、时段配置）
│   ├── data_fetcher.py       # 数据层（AKShare实时/历史接口、板块匹配）
│   ├── video_generator.py    # 表现层（matplotlib动画、早盘/午盘/全天特效）
│   ├── copy_generator.py     # 文案层（小红书风格分析文案生成）
│   ├── main.py               # CLI入口（参数解析、调度编排）
│   ├── web_app.py            # Web入口（FastAPI + 前端页面）
│   └── templates/
│       └── index.html        # Web前端页面
├── data/
│   └── YYYY-MM-DD/
│       ├── sectors.csv           # 20个板块资金流向数据（name, matched_name, net, source）
│       └── copy_早盘/午盘/全天.txt # 三篇小红书文案
└── output/
    └── YYYY-MM-DD/
        ├── 早盘.mp4            # 9:30→11:30（背景绿色调）
        ├── 午盘.mp4            # 13:00→15:00（背景红色调）
        └── 全天.mp4            # 9:30→15:00（带早盘/午盘分区标识）
```

## 快速开始

### 1. 安装 uv（如果还没有）

```bash
brew install uv
```

### 2. 启动 Web 界面（推荐）

```bash
cd /Users/dingchuan/Documents/Repos/a-share-flow-video
uv run python src/web_app.py
# 浏览器打开 http://localhost:8000
```

### 3. 命令行生成视频 + 文案

```bash
# 当天数据（自动拉取实时接口，模板文案）
uv run python src/main.py

# 历史某天
uv run python src/main.py 2026-05-07

# 多个日期
uv run python src/main.py 2026-05-06 2026-05-07

# AI 模式生成文案（需设置 OPENAI_API_KEY 环境变量）
OPENAI_API_KEY=sk-xxx uv run python src/main.py --ai 2026-05-07
```

### 4. 输出内容

运行后自动生成（以2026-05-07为例）：

| 输出 | 路径 | 说明 |
|---|---|---|
| 早盘视频 | `output/2026-05-07/早盘.mp4` | 9:30→11:30走势动画 |
| 午盘视频 | `output/2026-05-07/午盘.mp4` | 13:00→15:00走势动画 |
| 全天视频 | `output/2026-05-07/全天.mp4` | 全天走势+早盘/午盘分区 |
| 数据 | `data/2026-05-07/sectors.csv` | 20个板块资金流向数据 |
| 早盘文案 | `data/2026-05-07/copy_早盘.txt` | 小红书风格 |
| 午盘文案 | `data/2026-05-07/copy_午盘.txt` | 小红书风格 |
| 全天文案 | `data/2026-05-07/copy_全天.txt` | 小红书风格 |

## 数据获取逻辑

脚本按以下优先级获取数据：

1. **本地缓存**：`data/YYYY-MM-DD/sectors.csv` 存在 → 直接加载
2. **当天实时**：调用 AKShare `stock_fund_flow_concept` / `stock_fund_flow_industry` 即时接口
3. **历史日期**：遍历20个板块调用 `stock_concept_fund_flow_hist` 逐概念获取

## 视频效果

- **尺寸**：1080×1920 (9:16竖屏)
- **时长**：10秒/个
- **帧率**：30fps
- **板块**：20个热门板块动态折线图
- **风格**：深色科技风背景，折线带发光效果
- **全天版附加**：早盘/午盘背景分区色块 + 11:30虚线分隔

## Web 界面

启动后访问 `http://localhost:8000`，提供四个功能面板：

| 面板 | 功能 |
|---|---|
| **📋 数据** | 选择日期拉取数据、查看板块资金流向表格、搜索过滤 |
| **🎬 生成** | 选择日期/时段/文案模式，触发视频+文案生成 |
| **👁 预览** | 查看已生成视频（播放器）+ 模板/AI文案对比 |
| **⚙ 配置** | 设置 OpenAI API Key、接口地址、模型 |

配置保存到项目根目录 `.env` 文件，重启生效。

## 文案生成模式

| 模式 | 命令/Web选项 | 说明 |
|---|---|---|
| **模板** | `uv run python src/main.py` / 选择"模板文案" | 规则模板，基于数据统计自动生成 |
| **AI** | 添加 `--ai` 参数 / 选择"AI文案" | 调用 LLM API 生成 |

AI 模式通过 Web 配置页面或环境变量设置：

```bash
export OPENAI_API_KEY=sk-xxx
export OPENAI_BASE_URL=https://api.openai.com/v1  # 可选，兼容其他API
export AI_MODEL=gpt-4o-mini                       # 可选，默认gpt-4o-mini
```

AI 文案保存为 `copy_ai_早盘.txt`，模板文案保持 `copy_早盘.txt`，两者共存不覆盖。

## 自定义配置

编辑 `src/config.py`：

```python
WIDTH, HEIGHT = 1080, 1920   # 视频尺寸
FPS = 30                      # 帧率
DURATION = 10                 # 每段视频时长（秒）
color_map = { ... }           # 板块配色
SESSION_CONFIGS = { ... }     # 早盘/午盘/全天 x轴刻度与标题
```

## 板块列表

| 板块 | 板块 | 板块 | 板块 |
|------|------|------|------|
| 机器人 | 光纤概念 | 白酒 | 光伏概念 |
| 稀土永磁 | AI应用 | CPO | 商业航天 |
| 军工 | 电池 | 半导体 | 有色金属 |
| 贵金属 | 光伏设备 | 银行 | 消费电子 |
| 通信设备 | | | |

## 依赖管理

```bash
uv tree                           # 查看依赖
uv add package-name               # 添加依赖
uv run python src/main.py         # 运行
uv sync                           # 同步依赖
```

## 数据来源

- **AKShare**：开源财经数据接口库
- **东方财富**：概念板块资金流向数据

## License

MIT License
