import json
import urllib.request
import urllib.error
from datetime import datetime
import config
from config import SESSION_CONFIGS


def generate_copywriting(sectors_info, date_str, session):
    """根据板块资金流向数据生成小红书风格分析文案"""
    config = SESSION_CONFIGS[session]

    inflows = [(s['name'], s['net']) for s in sectors_info if s['net'] > 0]
    outflows = [(s['name'], s['net']) for s in sectors_info if s['net'] < 0]
    inflows.sort(key=lambda x: x[1], reverse=True)
    outflows.sort(key=lambda x: x[1])

    total_inflow = sum(net for _, net in inflows)
    total_outflow = abs(sum(net for _, net in outflows))
    net_total = sum(s['net'] for s in sectors_info)
    inflow_count = len(inflows)
    outflow_count = len(outflows)

    date_display = datetime.strptime(date_str, '%Y-%m-%d').strftime('%m月%d日')
    session_label = config['title_suffix']

    top_gainer = inflows[0] if inflows else None
    top_loser = outflows[0] if outflows else None

    lines = [f"📊 {date_display} {session_label}资金流向速览"]
    lines.append("")
    lines.append(f"今日重点监控{len(sectors_info)}个板块：")
    lines.append(f"💰 净流入 {inflow_count} 个 · 净流出 {outflow_count} 个")
    lines.append(f"📈 合计净{'流入' if net_total > 0 else '流出'} {abs(net_total):.1f}亿")
    lines.append("")

    if top_gainer:
        lines.append(f"🏆 净流入榜首：{top_gainer[0]} +{top_gainer[1]:.1f}亿")
    if top_loser:
        lines.append(f"⚠️ 净流出最多：{top_loser[0]} {top_loser[1]:.1f}亿")
    lines.append("")

    lines.append("🔥 资金净流入TOP5：")
    for i, (name, net) in enumerate(inflows[:5], 1):
        lines.append(f"  {i}. {name}  +{net:.1f}亿")
    lines.append("")

    lines.append("❄️ 资金净流出TOP5：")
    for i, (name, net) in enumerate(outflows[:5], 1):
        lines.append(f"  {i}. {name}  {net:.1f}亿")
    lines.append("")

    if inflows and outflows:
        if inflows[0][1] > abs(outflows[0][1]) * 3:
            sentiment = f"多头火力集中，{top_gainer[0]}大幅领跑"
        elif inflows[0][1] > abs(outflows[0][1]):
            sentiment = f"多头占优，{top_gainer[0]}引领上攻"
        elif inflow_count > outflow_count:
            sentiment = "做多情绪回暖，但力度有限"
        else:
            sentiment = "空头施压，谨慎观望为宜"

        if total_inflow > total_outflow * 1.5:
            lines.append(f"💡 市场判断：{sentiment}，主力进攻意愿较强")
        elif total_outflow > total_inflow * 1.5:
            lines.append(f"💡 市场判断：{sentiment}，资金出逃意愿明显")
        else:
            lines.append(f"💡 市场判断：{sentiment}，结构性行情延续")

    lines.append("")
    lines.append("#A股 #资金流向 #投资理财 #财经分析")
    lines.append(f"#{session_label}资金流向")

    return '\n'.join(lines)


def generate_copywriting_ai(sectors_info, date_str, session):
    session_config = SESSION_CONFIGS[session]
    session_label = session_config['title_suffix']
    date_display = datetime.strptime(date_str, '%Y-%m-%d').strftime('%m月%d日')

    inflows = [(s['name'], s['net']) for s in sectors_info if s['net'] > 0]
    outflows = [(s['name'], s['net']) for s in sectors_info if s['net'] < 0]
    inflows.sort(key=lambda x: x[1], reverse=True)
    outflows.sort(key=lambda x: x[1])
    net_total = sum(s['net'] for s in sectors_info)

    table = '板块,主力资金净流入(亿)\n'
    for s in sectors_info:
        table += f"{s['name']},{s['net']:.1f}\n"

    prompt = f"""你是一位小红书A股财经博主。现在是{date_display} {session_label}，请根据以下{len(sectors_info)}个板块的主力资金净流入数据，写一篇小红书笔记。

数据：
{net_total=:.1f}亿，流入{len(inflows)}个，流出{len(outflows)}个
流入TOP5：{', '.join(f'{n}(+{v:.1f}亿)' for n,v in inflows[:5])}
流出TOP5：{', '.join(f'{n}({v:.1f}亿)' for n,v in outflows[:5])}

全文数据表：
{table}

要求：
1. 标题要抓眼球，带数字或情绪
2. 分析今日板块情绪动向，点出最值得关注的板块
3. 给出一条具体操作建议
4. 语气像真实个人博主，不要AI腔
5. 结尾带话题标签：#A股 #{session_label}情绪流
6. 全文200字左右"""

    if not config.AI_API_KEY:
        raise ValueError("AI模式需要设置 OPENAI_API_KEY 环境变量")

    body = json.dumps({
        "model": config.AI_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.8,
        "max_tokens": 800,
    }).encode()

    req = urllib.request.Request(
        f"{config.AI_BASE_URL}/chat/completions",
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {config.AI_API_KEY}",
        },
    )

    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            result = json.loads(resp.read())
        return result["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as e:
        print(f"  AI API 请求失败: {e.code} {e.read().decode()}")
        raise
    except Exception as e:
        print(f"  AI API 请求异常: {e}")
        raise
