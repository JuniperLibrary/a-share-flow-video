## Goal
- 将A股板块资金流向视频生成器改造为 Bloomberg Terminal × TradingView × 科技电影HUD 风格的顶级情绪流动可视化工具

## Constraints & Preferences
- 视觉风格：Bloomberg Terminal / TradingView Premium Dark / Apple 发布会动态图形 / Netflix 金融纪录片 / 科技电影 HUD UI
- 颜色板：`#081018` `#0B1220` `#101826` `#0A0F18` 深蓝黑背景；曲线使用低饱和高级霓虹
- 布局：左图表 70% + 右排行榜 20% + HUD 元素 10%
- 数据：行业板块，动态 TOP10 净流入 + TOP10 净流出（同花顺优先/AKShare降级）
- 主线自动识别：主力资金净流入绝对值最大的板块获得增强发光、更粗线条、更高亮度标签
- 动画：时间轴推进、曲线实时生长、电影级 easing 慢启动慢结束
- 输出：9:16 竖屏，H.264，30fps
- 渲染引擎：Remotion (React + TypeScript) via `npx remotion render`
- 禁止：matplotlib 默认风格 / Excel图表 / 传统ECharts / 高饱和彩色UI / 彩虹色科技风
- 品牌为"情绪流动可视化"

## Progress
### Done
- 视频标题去掉 `%A`（周几英文），改为纯 `%m-%d`
- 标题改为彩色渐变"板块情绪流"（5字暖→冷渐变：`['#f87171', '#fb923c', '#fbbf24', '#4ade80', '#2dd4bf']`）
- 全系统统一使用"主力资金净流入"命名
- 数据对比验证功能完整实现：fetch_comparison_data() / GET /api/compare / POST /api/sectors/update
- 每个来源数值旁带替换按钮，最右侧可手动输入，自动保存（600ms 防抖写入 CSV）
- 对比默认值优先取同花顺来源
- 品牌改为"情绪流动可视化"（Web标题、FastAPI title、副标题、AI提示词、终端输出）
- **（最新）Remotion 渲染管线上线**：用 React + SVG + Remotion 替代 matplotlib + FuncAnimation
- 深蓝黑渐变背景 + HUD 科技网格 + 极弱雷达扫描弧线 + 中央辉光
- 平滑 SVG 曲线（二次贝塞尔插值），分层渲染（外发光 / 内发光 / 主线）
- 主线识别系统：主力资金净流入绝对值最大的板块自动获得更粗线条、更强发光、更大标签
- 右侧资金排行榜：逐行显现动画，两组TOP10（净流入↑ + 净流出↓）
- 实时悬浮标签：曲线端点白点 + 板块名+净值标签，自动水平对齐
- 开盘/强板块/弱板块/收盘 事件通知系统（Bloomberg 风格底部弹出）
- 80 粒子循环上浮系统（确定性的种子随机，可复现）
- Remotion render 桥接：remotion_renderer.py 将 sectors_info + date_str 转为 JSON props 传递给 Remotion
- main.py 简化：不再分时段生成视频，统一改为全天视频输出
- 数据源从概念板块改为行业板块：同花顺行业资金流(hyzjl)优先，AKShare(stock_fund_flow_industry)降级
- 动态 TOP10 + TOP10：不再使用固定板块列表，取当天所有行业板块中净流入/流出各前10
- 删除 `config.py` 的 `color_map`/`target_sectors`，改为 `TOP_COUNT` 常量
- 删除 `data_fetcher.py` 的概念映射/匹配逻辑，简化数据获取
- 排行榜分两组：净流入 TOP10（绿色↑）+ 净流出 TOP10（红色↓）
- 颜色动态分配：净流入用色板前半段，净流出用后半段
- **（最新）10项核心优化完成**：
  1. Negative Compression System：负值区域非线性压缩（0~-80放大，-80~-300压缩）
  2. Bearish Flow Mode：空头市场自动下移零轴、强化资金撤退氛围
  3. Timeline 精简：只保留3~5个关键事件（开盘异动/主线确认/午后拉升/尾盘加速）
  4. 排行榜优化：TOP10展示，强化市场主线
  5. Visibility Priority System：TOP3高亮/TOP4-8弱化/其余微弱背景线
  6. Event-Link System：事件触发时对应曲线自动pulse/glow/focus
  7. Market Sentiment Color System：市场情绪色温变化（弱势偏冷/升温提亮/尾盘暖色）
  8. 机构化标题："板块情绪流"5字渐变 + "主力资金净流入（亿）"副标题
  9. 实时监控感：scan line / live pulse / blinking LIVE indicator / HUD动态刷新
  10. 移动端(9:16) + TV端(16:9)双格式适配，自动同时生成
- **修复**：event_analyzer.py 重复 except 块已清理

### In Progress
- (none)

### Blocked
- AKShare `push2his` 外部 API 间歇性超时问题仍然存在（与本次改动无关）

## Key Decisions
- 每个数据格旁的 `[替换]` 按钮只替换该行该格的值，不做整列替换
- **数据源改为行业板块**：行业板块覆盖更全面，用户关注度更高
- **动态 TOP10+TOP10**：不再固定指定板块，由数据驱动取最强/最弱各10个
- **同花顺行业资金流优先**：`data.10jqka.com.cn/funds/hyzjl/` 数据更新更及时
- 品牌改为"情绪流动可视化"：与 sentiment 语义一致
- **渲染引擎选择 Remotion**（React + TypeScript + SVG），优于 matplotlib（效果上限低）和纯 Canvas（排版困难）
- 使用 `npx remotion render` CLI 模式从 Python 调用，数据通过 JSON `--props` 传递
- 曲线数据在 JS 端用种子随机生成（确定性），避免 Python→JSON 传输大量浮点数
- CSS transition 不适合 Remotion（每帧独立渲染），改用 frame 计数实现逐帧动画
- 事件通知基于数据自动生成（开盘/最强板块/最弱板块/收盘），非外部新闻输入

## Next Steps
1. （可选）添加音频轨道
2. 优化 Remotion 渲染速度
3. 重启 web 服务
4. AKShare 历史数据测试

## Critical Context
- **渲染管线已全部改为 Remotion**，不再依赖 matplotlib。node_modules 在 `src/renderer/` 下，约 483MB
- **数据源改为行业板块**（同花顺行业资金流/AKShare），不再是概念板块
- **数据是动态 TOP10 + TOP10**，不再有固定 sector 列表
- Remotion 入口：`src/renderer/src/index.ts` → `Root.tsx` → `BloombergVideo.tsx`
- Python 调用方式：`remotion_renderer.render_video(sectors_info, date_str, output_path, format='mobile'|'tv')`
  - → `npx remotion render src/index.ts BloombergVideo out.mp4 --props='{...}' --overwrite`（移动端 1080×1920）
  - → `npx remotion render src/index.ts BloombergVideoTV out_tv.mp4 --props='{...}' --overwrite`（TV端 1920×1080）
- 数据传递路径：Python (sectors_info) → JSON props → Remotion `getInputProps()` → 各组件
- 曲线数据在 JS 中用种子随机生成，保证可复现
- 事件通知 4 个：开盘 (2%)、最强板块 (35%)、最弱板块 (60%)、收盘 (92%)
- 排名面板分两组：净流入 TOP10 (绿色↑) + 净流出 TOP10 (红色↓)，每组逐行显现
- 粒子 80 个，循环周期 600 帧
- 雷达扫描弧线从底部中心向上扫描，周期为 2 倍视频时长
- `RENDERER_DIR = src/renderer/`，remotion 配置在 `package.json` 中
- `config.py` 只保留 FPS / DURATION / WIDTH / HEIGHT / TOP_COUNT
- `main.py` 不再分时段，`_generate_all` 只生成一个全天视频
- **双格式输出**：每次运行同时生成移动端(9:16)和TV端(16:9)两个视频

## Relevant Files
- **src/renderer/src/** (Remotion 项目，9 个组件):
  - `BloombergVideo.tsx` — 主组合组件，编排所有图层
  - `Background.tsx` — 深蓝黑渐变背景 + HUD 网格 + 雷达扫描 + 中央辉光
  - `Header.tsx` — 日期 + "板块情绪流" 5 字彩色渐变 + LIVE 指示器
  - `Chart.tsx` — SVG 曲线图表：网格/零轴/曲线/端点/标签，主线识别
  - `RankingPanel.tsx` — 右侧双组排行榜（净流入 TOP10 + 净流出 TOP10）
  - `Events.tsx` — Bloomberg 风格底部事件通知系统
  - `Particles.tsx` — 80 粒子循环上浮系统
  - `Timeline.tsx` — 时间线关键事件（3-5个）
  - `Ticker.tsx` — 底部滚动资金流资讯
  - `types.ts` / `Root.tsx` / `index.ts`
- **src/remotion_renderer.py** — Python → Remotion 桥接
- **src/video_generator.py** — 轻量包装器，兼容 main.py/scheduler.py/web_app.py
- **src/main.py** — CLI 入口，只生成单一全天视频
- **src/data_fetcher.py** — 数据获取：同花顺优先，AKShare 降级，返回 TOP10+TOP10

## 1. User Requests (As-Is)
- 去掉视频标题的周几英文 → ✅
- 标题彩色渲染 → ✅
- 数据对比验证 + 一键替换按钮 + 手动输入 → ✅
- 全系统统一使用 "主力资金净流入" → ✅
- 品牌改为"情绪流动可视化" → ✅
- 金融数据电影化设计 → ✅
- Remotion 路线确认 → ✅
- **行业板块数据 + TOP10涨幅+TOP10跌幅 → ✅**
- **取消固定板块列表，动态取数据 → ✅**

## 2. Final Goal
- Bloomberg Terminal × TradingView × 科技电影HUD 风格的 A股情绪流动可视化视频生成器
- Remotion (React+SVG) 渲染，行业板块动态 TOP10+TOP10，主线自动识别，事件通知系统，粒子+HUD 背景
- 保留数据对比验证 Web UI，"主力资金净流入"命名

## 3. Work Completed
- Remotion 渲染管线全面替换 matplotlib：7 个 React 组件
- Python → Remotion 桥接（JSON props + npx remotion render）
- 深蓝黑渐变 + HUD 网格 + 雷达扫描 + 粒子流动 背景层
- SVG 平滑曲线 + 三层渲染（外发光/内发光/主线）
- 主线识别：最强板块自动增强
- 右侧双组排行榜（净流入 TOP10 + 净流出 TOP10）
- Bloomberg 风格底部事件通知
- main.py/web_app/scheduler 简化，去除 DPI 和时段循环
- 流水线端到端测试通过
- **数据源切换为行业板块（同花顺 hyzjl/AKShare）**
- **动态 TOP10 净流入 + TOP10 净流出**
- **排行榜改双组布局**

## 4. Remaining Tasks
- 可选：音频轨道
- 优化渲染速度
- 重启 web 服务

## 5. Active Working Context (For Seamless Continuation)
- **渲染命令**：`.venv/bin/python3 src/main.py`
- **数据来源**：同花顺行业资金流 `https://data.10jqka.com.cn/funds/hyzjl/`（降级: AKShare）
- **数据模式**：动态 TOP10 净流入 + TOP10 净流出，不再固定列表
- **输出**：`output/YYYY-MM-DD/全天.mp4`
- **node_modules**：`src/renderer/node_modules/`（483MB），使用腾讯 npm 镜像安装
- **Remotion 版本**：4.0.x
- **入口文件**：`src/renderer/src/index.ts`
- **渲染耗时**：首次 bundle ~10s + 300 帧渲染 ~15s
- **配色**：动态分配，COLOR_PALETTE 色板（净流入用前半段、净流出用后半段）
- **数据确定性**：`generateCurve()` 使用种子随机（seed = index*9999+42）

## 6. Explicit Constraints
- 禁止：matplotlib 默认风格 / Excel图表 / 传统ECharts / 彩虹色科技风
- 禁止：花哨 / 低级发光 / 杂乱布局 / 高饱和彩色UI / 密集网格线
- 禁止：锯齿感 / 生硬动画 / 高亮刺眼
- 禁止：花里胡哨 / 快速闪烁 / 强烈故障风
- 目标：把A股资金流向拍成一部金融科技纪录片

## 7. Agent Verification State
- **Current Agent**: Sisyphus
- **Verification Progress**: 所有 Python 文件编译通过；TypeScript 编译通过
- **Acceptance Status**: 代码修改完成，等待端到端渲染测试

## 8. Delegated Agent Sessions
- (none)
