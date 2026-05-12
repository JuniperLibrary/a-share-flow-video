import sys
import os
import warnings
import pandas as pd
from datetime import datetime
from config import PROJECT_ROOT
from data_fetcher import (
    fetch_industry_top_bottom,
    fetch_concept_top_bottom,
    fetch_historical_sectors,
    fetch_all_sectors,
    save_daily_data,
)
from event_analyzer import analyze_all_content, get_fallback_events
from video_generator import generate_video
from copy_generator import generate_copywriting, generate_copywriting_ai

warnings.filterwarnings('ignore')


def print_sectors_table(sectors_info):
    print()
    type_label = "行业" if sectors_info and sectors_info[0].get("source") == "industry" else "概念"
    print("=" * 65)
    print(f"{'板块':<12} | {'主力资金净流入(亿)':>10} | {'趋势':>6} | {'类型':<6}")
    print("-" * 65)
    for info in sectors_info:
        name = info['name']
        net = info['net']
        trend = '↑ 净流入' if net > 0 else '↓ 净流出'
        source = info.get('source', '-')
        print(f"{name:<12} | {net:>10.2f} | {trend:>6} | {source:<6}")
    print("=" * 65)
    print()


def get_valid_sessions(date_str):
    today = datetime.now().strftime('%Y-%m-%d')
    if date_str != today:
        return ['morning', 'afternoon', 'full']

    now = datetime.now()
    h = now.hour * 100 + now.minute

    if h < 930:
        print("  提示: 今日尚未开盘")
        return []
    elif h < 1130:
        return ['morning']
    elif h < 1300:
        return ['morning']
    elif h < 1500:
        return ['morning', 'full']
    else:
        return ['full']


def _generate_all(sectors_info, date_str, date_dir, use_ai=False, sector_type="industry", format="mobile", content=None):
    os.makedirs(date_dir, exist_ok=True)

    if content is None:
        content = analyze_and_get_all_content(date_str, sector_type)

    events, timeline, ticker = content

    generate_video(
        sectors_info, date_str, sector_type=sector_type,
        events=events, timeline_events=timeline, ticker_items=ticker,
        format=format,
    )
    format_label = "移动端" if format == "mobile" else "TV端"
    print(f"视频已保存: output/{date_str}/全天{format_label}.mp4")

    copy_text = generate_copywriting_ai(sectors_info, date_str, 'full') if use_ai else generate_copywriting(sectors_info, date_str, 'full')
    suffix = '_ai' if use_ai else ''
    with open(os.path.join(date_dir, f'copy{suffix}_全天.txt'), 'w', encoding='utf-8') as f:
        f.write(copy_text)
    print(f"文案已保存: copy{suffix}_全天.txt")

    df = pd.DataFrame(sectors_info)
    type_suffix = "" if sector_type == "industry" else f"_{sector_type}"
    df.to_csv(os.path.join(date_dir, f'data{type_suffix}_全天.csv'), index=False, encoding='utf-8-sig')
    print(f"数据已保存: data{type_suffix}_全天.csv")


def analyze_and_get_all_content(date_str, sector_type="industry"):
    from remotion_renderer import TOTAL_FRAMES
    print("  [事件分析] 正在分析市场事件...")
    industry_sectors, concept_sectors = fetch_all_sectors(sector_type)
    if not industry_sectors and not concept_sectors:
        print("  [事件分析] 无板块数据，使用默认事件")
        return get_fallback_events(TOTAL_FRAMES), [], []
    events, timeline, ticker = analyze_all_content(industry_sectors, concept_sectors, date_str)
    if not events and not timeline and not ticker:
        print("  [事件分析] 大模型分析失败，使用默认事件")
        return get_fallback_events(TOTAL_FRAMES), [], []
    print(f"  [事件分析] 获得 {len(events)}个事件 + {len(timeline)}条时间线 + {len(ticker)}条资讯")
    return events, timeline, ticker


def process_date(date_str, use_ai=False, sector_type="industry"):
    type_label = "行业" if sector_type == "industry" else "概念"
    print(f"\n{'=' * 70}")
    print(f"处理日期: {date_str} ({type_label}板块)")
    print(f"{'=' * 70}")

    try:
        datetime.strptime(date_str, '%Y-%m-%d')
    except ValueError:
        print(f"错误: 无效日期格式 '{date_str}'，请使用 YYYY-MM-DD 格式")
        return False

    date_dir = os.path.join(PROJECT_ROOT, 'data', date_str)
    type_suffix = "" if sector_type == "industry" else f"_{sector_type}"
    sectors_file = os.path.join(date_dir, f'sectors{type_suffix}.csv')

    today = datetime.now().strftime('%Y-%m-%d')

    sessions = get_valid_sessions(date_str)
    if not sessions:
        print("  当前时段无可生成的视频")
        return True

    if os.path.exists(sectors_file):
        print(f"从本地加载 {date_str} {type_label}数据...")
        sectors_info = pd.read_csv(sectors_file).to_dict('records')
        print(f"已加载 {len(sectors_info)} 个{type_label}板块")
        print_sectors_table(sectors_info)
        content = analyze_and_get_all_content(date_str, sector_type)
        _generate_all(sectors_info, date_str, date_dir, use_ai, sector_type, "mobile", content)
        _generate_all(sectors_info, date_str, date_dir, use_ai, sector_type, "tv", content)
        return True

    if date_str == today:
        print(f"获取 {date_str} 实时{type_label}板块数据...")
        if sector_type == "industry":
            sectors_info = fetch_industry_top_bottom()
        else:
            sectors_info = fetch_concept_top_bottom()
        if not sectors_info:
            print(f"错误: 无法获取{type_label}板块数据")
            return False
        save_daily_data(sectors_info, date_str, sector_type)
        inflow_count = sum(1 for s in sectors_info if s.get("rank_group") == "inflow")
        outflow_count = len(sectors_info) - inflow_count
        print(f"净流入 {inflow_count} 个 + 净流出 {outflow_count} 个 = {len(sectors_info)} 个{type_label}板块")
        print_sectors_table(sectors_info)
        content = analyze_and_get_all_content(date_str, sector_type)
        _generate_all(sectors_info, date_str, date_dir, use_ai, sector_type, "mobile", content)
        _generate_all(sectors_info, date_str, date_dir, use_ai, sector_type, "tv", content)
        return True

    print(f"尝试获取 {date_str} 历史{type_label}数据...")
    sectors_info = fetch_historical_sectors(date_str, sector_type)
    if not sectors_info:
        print(f"错误: {date_str} 历史数据获取失败")
        print(f"提示: 请检查网络连接，或手动下载数据到 data/{date_str}/sectors{type_suffix}.csv")
        return False

    save_daily_data(sectors_info, date_str, sector_type)
    inflow_count = sum(1 for s in sectors_info if s.get("net", 0) >= 0)
    outflow_count = len(sectors_info) - inflow_count
    print(f"净流入 {inflow_count} 个 + 净流出 {outflow_count} 个 = {len(sectors_info)} 个{type_label}板块")
    print_sectors_table(sectors_info)
    content = analyze_and_get_all_content(date_str, sector_type)
    _generate_all(sectors_info, date_str, date_dir, use_ai, sector_type, "mobile", content)
    _generate_all(sectors_info, date_str, date_dir, use_ai, sector_type, "tv", content)
    return True


def main():
    use_ai = '--ai' in sys.argv

    sector_type = "industry"
    if '--concept' in sys.argv:
        sector_type = "concept"
        sys.argv.remove('--concept')
    elif '--industry' in sys.argv:
        sector_type = "industry"
        sys.argv.remove('--industry')

    raw_args = [a for a in sys.argv[1:] if a != '--ai']

    dates = raw_args if raw_args else [datetime.now().strftime('%Y-%m-%d')]

    mode = 'AI' if use_ai else '模板'
    type_label = '概念' if sector_type == 'concept' else '行业'
    print(f"=== {type_label}板块资金流向视频生成（{mode}模式） ===")
    print(f"将处理 {len(dates)} 个日期: {', '.join(dates)}")

    success_count = 0
    for date_str in dates:
        if process_date(date_str, use_ai, sector_type):
            success_count += 1

    print(f"\n{'=' * 70}")
    print(f"完成！成功处理 {success_count}/{len(dates)} 个日期")
    print(f"输出目录: output/YYYY-MM-DD/")
    print(f"数据目录: data/YYYY-MM-DD/")
    print(f"{'=' * 70}")


if __name__ == '__main__':
    main()
