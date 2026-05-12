"""
事件分析模块 - 调用大模型分析行业+概念板块数据，生成市场事件、时间线、滚动资讯
"""
import json
import ssl
import urllib.request
import urllib.error
import re
from typing import List, Dict, Any, Tuple
from datetime import datetime
from config import AI_API_KEY, AI_BASE_URL, AI_MODEL

_ssl_context = ssl.create_default_context()
_ssl_context.check_hostname = False
_ssl_context.verify_mode = ssl.CERT_NONE

_TRADING_RANGES = [(0, 120), (210, 330)]


def _is_valid_time_minutes(m: int) -> bool:
    return any(lo <= m <= hi for lo, hi in _TRADING_RANGES)


def _clamp_timeline(events: List[Dict]) -> List[Dict]:
    fixed = []
    for ev in events:
        m = ev.get("timeMinutes", 0)
        if not _is_valid_time_minutes(m):
            if m < 0:
                m = 0
            elif m < 120:
                m = min(m, 120)
            elif m < 210:
                m = 210
            else:
                m = min(m, 330)
            ev["timeMinutes"] = m
            h = 9 + m // 60
            mn = m % 60
            ev["time"] = f"{h:02d}:{mn:02d}"
        fixed.append(ev)
    return sorted(fixed, key=lambda x: x["timeMinutes"])


def _data_driven_generate(
    industry_sectors: List[Dict[str, Any]],
    concept_sectors: List[Dict[str, Any]],
) -> Tuple[List[Dict], List[Dict], List[Dict]]:
    all_sectors = sorted(industry_sectors + concept_sectors, key=lambda x: abs(x.get('net', 0)), reverse=True)
    top_in = [s for s in all_sectors if s.get('net', 0) > 0][:4]
    top_out = [s for s in all_sectors if s.get('net', 0) < 0][:4]
    inflow_count = sum(1 for s in all_sectors if s.get('net', 0) > 0)
    outflow_count = len(all_sectors) - inflow_count
    total_net = sum(s.get('net', 0) for s in all_sectors)

    timeline = []

    timeline.append({
        "time": "09:35", "timeMinutes": 5,
        "sector": top_in[0]["name"] if top_in else "市场",
        "title": f"{top_in[0]['name']}开盘活跃" if top_in else "A股开盘异动",
        "description": f"资金净流入{top_in[0]['net']:.1f}亿" if top_in else "主力资金持续流入",
        "sentiment": "positive",
    })

    if len(top_in) > 1:
        timeline.append({
            "time": "10:15", "timeMinutes": 45,
            "sector": top_in[1]["name"],
            "title": f"{top_in[1]['name']}持续走强",
            "description": f"资金净流入{top_in[1]['net']:.1f}亿",
            "sentiment": "positive",
        })

    if top_out:
        timeline.append({
            "time": "10:48", "timeMinutes": 78,
            "sector": top_out[0]["name"],
            "title": f"{top_out[0]['name']}承压调整",
            "description": f"资金净流出{abs(top_out[0]['net']):.1f}亿",
            "sentiment": "negative",
        })

    if top_in:
        s = top_in[0]
        timeline.append({
            "time": "11:15", "timeMinutes": 105,
            "sector": s["name"],
            "title": f"{s['name']}资金加速流入",
            "description": f"净流入突破{abs(s['net']):.0f}亿",
            "sentiment": "positive",
        })

    if top_in:
        s = top_in[0]
        timeline.append({
            "time": "13:15", "timeMinutes": 225,
            "sector": s["name"],
            "title": f"{s['name']}午后强势",
            "description": f"资金持续涌入，净流入{s['net']:.1f}亿",
            "sentiment": "positive",
        })

    if top_out:
        s = top_out[0]
        timeline.append({
            "time": "14:10", "timeMinutes": 310,
            "sector": s["name"],
            "title": f"{s['name']}加速流出",
            "description": f"净流出{abs(s['net']):.1f}亿，资金离场",
            "sentiment": "negative",
        })

    sentiment_desc = "偏多" if inflow_count > outflow_count else "偏空" if outflow_count > inflow_count else "均衡"
    timeline.append({
        "time": "14:32", "timeMinutes": 332,
        "sector": "市场",
        "title": f"市场情绪{sentiment_desc}",
        "description": f"净流入{inflow_count} vs 流出{outflow_count}板块",
        "sentiment": "neutral",
    })

    timeline.append({
        "time": "14:55", "timeMinutes": 355,
        "sector": "市场",
        "title": "尾盘资金动向",
        "description": f"全天合计{total_net:+.1f}亿",
        "sentiment": "positive" if total_net > 0 else "negative",
    })

    ticker = []
    ticker.append({"time": "09:30", "text": "A股开盘，板块资金流向实时更新"})
    for s in top_in[:3]:
        ticker.append({"time": "10:00", "text": f"{s['name']}净流入{s['net']:.1f}亿"})
    for s in top_out[:3]:
        ticker.append({"time": "11:00", "text": f"{s['name']}净流出{abs(s['net']):.1f}亿"})
    ticker.append({"time": "13:30", "text": f"市场整体{total_net:+.1f}亿"})
    ticker.append({"time": "14:55", "text": "尾盘资金加速流动"})

    events = [
        {"event_type": "market", "frame": 5, "text": "A股开盘", "subtext": f"资金{sentiment_desc}，{inflow_count}板块流入", "importance": 2},
    ]
    if top_in:
        events.append({"event_type": "concentration", "frame": 35, "text": f"{top_in[0]['name']}领涨", "subtext": f"净流入{top_in[0]['net']:.1f}亿", "importance": 3})
    if top_out:
        events.append({"event_type": "aberration", "frame": 60, "text": f"{top_out[0]['name']}承压", "subtext": f"净流出{abs(top_out[0]['net']):.1f}亿", "importance": 2})
    events.append({"event_type": "market", "frame": 92, "text": "收盘", "subtext": f"全天{total_net:+.1f}亿", "importance": 2})

    print(f"  [事件分析] 数据驱动生成: {len(events)}个事件 + {len(timeline)}条时间线 + {len(ticker)}条资讯")
    return events, timeline, ticker


def analyze_all_content(
    industry_sectors: List[Dict[str, Any]],
    concept_sectors: List[Dict[str, Any]],
    date_str: str
) -> Tuple[List[Dict], List[Dict], List[Dict]]:
    if not AI_API_KEY:
        print("  [事件分析] 未设置 AI_API_KEY，使用数据驱动生成")
        return _data_driven_generate(industry_sectors, concept_sectors)

    date_display = datetime.strptime(date_str, '%Y-%m-%d').strftime('%m月%d日')

    industry_in = sorted([s for s in industry_sectors if s.get('net', 0) > 0], key=lambda x: x['net'], reverse=True)
    industry_out = sorted([s for s in industry_sectors if s.get('net', 0) < 0], key=lambda x: x['net'])
    concept_in = sorted([s for s in concept_sectors if s.get('net', 0) > 0], key=lambda x: x['net'], reverse=True)
    concept_out = sorted([s for s in concept_sectors if s.get('net', 0) < 0], key=lambda x: x['net'])

    total_in = sum(s.get('net', 0) for s in industry_in + concept_in)
    total_out = abs(sum(s.get('net', 0) for s in industry_out + concept_out))
    total_net = total_in - total_out

    data_summary = f"""
## {date_display} A股板块资金流向数据

### 整体概况
- 行业板块: {len(industry_sectors)}个 (流入{len(industry_in)}/流出{len(industry_out)})
- 概念板块: {len(concept_sectors)}个 (流入{len(concept_in)}/流出{len(concept_out)})
- 合计净流入: {total_net:+.1f}亿

### 行业板块 TOP5 流入
{chr(10).join(f'- {s["name"]}: +{s["net"]:.1f}亿' for s in industry_in[:5]) if industry_in else '无'}

### 行业板块 TOP5 流出
{chr(10).join(f'- {s["name"]}: {s["net"]:.1f}亿' for s in industry_out[:5]) if industry_out else '无'}

### 概念板块 TOP5 流入
{chr(10).join(f'- {s["name"]}: +{s["net"]:.1f}亿' for s in concept_in[:5]) if concept_in else '无'}

### 概念板块 TOP5 流出
{chr(10).join(f'- {s["name"]}: {s["net"]:.1f}亿' for s in concept_out[:5]) if concept_out else '无'}
"""

    prompt = f"""你是一位A股市场资深分析师。请根据以下板块资金流向数据，分析并生成三类内容。

## 数据摘要
{data_summary}

## A股交易时间规则
- 上午: 09:30 - 11:30
- 午休: 11:30 - 13:00（闭盘，不产生事件）
- 下午: 13:00 - 15:00
- 所有事件的 time 字段必须在以上交易时段内，禁止出现 11:31-12:59 的时间

## 输出要求
请严格按以下 JSON 格式输出一个对象，包含三个字段：

### 1. timelineEvents（市场事件时间线，6-8个）
按交易时间顺序排列的关键事件，每个包含：
- time: 时间 "HH:MM"（必须在 09:30-11:30 或 13:00-15:00 范围内）
- timeMinutes: 从09:30起的分钟数（如09:35=5, 10:15=45, 13:15=225, 14:10=310）
- sector: 相关板块名（必须是数据中实际存在的板块）
- title: 事件标题（10字以内，包含板块名）
- description: 事件描述（20字以内，包含具体数值如"净流入XX亿"）
- sentiment: "positive" / "negative" / "neutral"

### 2. tickerItems（底部滚动资讯，8-10条）
简短的市场动态消息，每个包含：
- time: 时间 "HH:MM"（必须在交易时段内）
- text: 资讯内容（15字以内，包含板块名和数值）

### 3. events（底部弹窗事件，4-5个）
重要市场事件，每个包含：
- event_type: "market"/"sentiment"/"rotation"/"aberration"
- frame: 时间位置百分比（0-100）
- text: 主标题（10字以内）
- subtext: 副标题（20字以内）
- importance: 重要程度 1/2/3

## 注意事项
- timelineEvents 的 timeMinutes 必须按升序排列
- tickerItems 的 time 从早到晚排列
- events 的 frame 从低到高分布（开盘5%，盘中30-60%，收盘90%+）
- 所有内容必须基于实际数据，不要编造数据
- 板块名和数值必须与数据摘要一致
- 必须输出有效的 JSON 对象，不要有其他内容

输出格式：
{{
  "timelineEvents": [...],
  "tickerItems": [...],
  "events": [...]
}}"""

    body = json.dumps({
        "model": AI_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.7,
        "max_tokens": 3000,
    }).encode()

    req = urllib.request.Request(
        f"{AI_BASE_URL}/chat/completions",
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {AI_API_KEY}",
        },
    )

    try:
        import time
        last_error = None
        for attempt in range(2):
            try:
                with urllib.request.urlopen(req, timeout=60, context=_ssl_context) as resp:
                    result = json.loads(resp.read())
                content = result["choices"][0]["message"]["content"]

                json_match = re.search(r'\{[\s\S]*\}', content)
                if json_match:
                    data = json.loads(json_match.group())
                    timeline = _clamp_timeline(data.get("timelineEvents", []))
                    ticker = data.get("tickerItems", [])
                    events = data.get("events", [])
                    print(f"  [事件分析] 大模型生成: {len(events)}个事件 + {len(timeline)}条时间线 + {len(ticker)}条资讯")
                    return events, timeline, ticker
                else:
                    print(f"  [事件分析] 大模型返回格式异常")
                    return [], [], []
            except Exception as e:
                last_error = e
                if attempt == 0:
                    time.sleep(1)
                    continue
                raise last_error

    except urllib.error.HTTPError as e:
        print(f"  [事件分析] API 请求失败: {e.code}，使用数据驱动生成")
        return _data_driven_generate(industry_sectors, concept_sectors)
    except ssl.SSLError as e:
        print(f"  [事件分析] SSL 连接异常: {e}，使用数据驱动生成")
        return _data_driven_generate(industry_sectors, concept_sectors)
    except Exception as e:
        print(f"  [事件分析] 异常: {e}，使用数据驱动生成")
        return _data_driven_generate(industry_sectors, concept_sectors)


def get_fallback_events(total_frames: int) -> List[Dict[str, Any]]:
    return [
        {"event_type": "market", "frame": round(total_frames * 0.02), "text": "A股开盘", "subtext": "主力资金持续流入", "importance": 2},
        {"event_type": "sentiment", "frame": round(total_frames * 0.35), "text": "市场情绪偏多", "subtext": "资金积极布局", "importance": 2},
        {"event_type": "rotation", "frame": round(total_frames * 0.60), "text": "板块分化明显", "subtext": "资金轮动加剧", "importance": 2},
        {"event_type": "market", "frame": round(total_frames * 0.92), "text": "收盘", "subtext": "今日板块情绪分化明显", "importance": 2},
    ]
