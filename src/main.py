import sys
import os
import warnings
import pandas as pd
from datetime import datetime
from config import PROJECT_ROOT
from data_fetcher import fetch_industry_top_bottom, fetch_historical_sectors, save_daily_data
from video_generator import generate_video
from copy_generator import generate_copywriting, generate_copywriting_ai

warnings.filterwarnings('ignore')


def print_sectors_table(sectors_info):
    print()
    print("=" * 65)
    print(f"{'板块':<12} | {'主力资金净流入(亿)':>10} | {'趋势':>6} | {'来源':<10}")
    print("-" * 65)
    for info in sectors_info:
        name = info['name']
        net = info['net']
        trend = '↑ 净流入' if net > 0 else '↓ 净流出'
        source = info.get('source', '-')
        print(f"{name:<12} | {net:>10.2f} | {trend:>6} | {source:<10}")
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


def _generate_all(sectors_info, date_str, date_dir, use_ai=False):
    os.makedirs(date_dir, exist_ok=True)
    # 生成一个全天视频（Remotion 渲染，不再分时段）
    generate_video(sectors_info, date_str)
    print(f"视频已保存: output/{date_str}/全天.mp4")

    # 文案仍然分时段生成（保留原有行为）
    copy_text = generate_copywriting_ai(sectors_info, date_str, 'full') if use_ai else generate_copywriting(sectors_info, date_str, 'full')
    suffix = '_ai' if use_ai else ''
    with open(os.path.join(date_dir, f'copy{suffix}_全天.txt'), 'w', encoding='utf-8') as f:
        f.write(copy_text)
    print(f"文案已保存: copy{suffix}_全天.txt")

    # 保存数据
    df = pd.DataFrame(sectors_info)
    df.to_csv(os.path.join(date_dir, 'data_全天.csv'), index=False, encoding='utf-8-sig')
    print(f"数据已保存: data_全天.csv")


def process_date(date_str, use_ai=False):
    print(f"\n{'=' * 70}")
    print(f"处理日期: {date_str}")
    print(f"{'=' * 70}")

    try:
        datetime.strptime(date_str, '%Y-%m-%d')
    except ValueError:
        print(f"错误: 无效日期格式 '{date_str}'，请使用 YYYY-MM-DD 格式")
        return False

    date_dir = os.path.join(PROJECT_ROOT, 'data', date_str)
    sectors_file = os.path.join(date_dir, 'sectors.csv')

    today = datetime.now().strftime('%Y-%m-%d')

    sessions = get_valid_sessions(date_str)
    if not sessions:
        print("  当前时段无可生成的视频")
        return True

    # 优先使用本地缓存
    if os.path.exists(sectors_file):
        print(f"从本地加载 {date_str} 数据...")
        sectors_info = pd.read_csv(sectors_file).to_dict('records')
        print(f"已加载 {len(sectors_info)} 个行业板块")
        print_sectors_table(sectors_info)
        _generate_all(sectors_info, date_str, date_dir, use_ai)
        return True

    # 当天 → 获取实时行业板块 TOP10 + TOP10
    if date_str == today:
        print(f"获取 {date_str} 实时行业板块数据...")
        sectors_info = fetch_industry_top_bottom()
        if not sectors_info:
            print("错误: 无法获取行业板块数据")
            return False
        save_daily_data(sectors_info, date_str)
        inflow_count = sum(1 for s in sectors_info if s.get("rank_group") == "inflow")
        outflow_count = len(sectors_info) - inflow_count
        print(f"净流入 {inflow_count} 个 + 净流出 {outflow_count} 个 = {len(sectors_info)} 个行业板块")
        print_sectors_table(sectors_info)
        _generate_all(sectors_info, date_str, date_dir, use_ai)
        return True

    # 历史日期 → AKShare历史接口
    print(f"尝试获取 {date_str} 历史行业数据...")
    sectors_info = fetch_historical_sectors(date_str)
    if not sectors_info:
        print(f"错误: {date_str} 历史数据获取失败")
        print(f"提示: 请检查网络连接，或手动下载数据到 data/{date_str}/sectors.csv")
        return False

    save_daily_data(sectors_info, date_str)
    inflow_count = sum(1 for s in sectors_info if s.get("net", 0) >= 0)
    outflow_count = len(sectors_info) - inflow_count
    print(f"净流入 {inflow_count} 个 + 净流出 {outflow_count} 个 = {len(sectors_info)} 个行业板块")
    print_sectors_table(sectors_info)
    _generate_all(sectors_info, date_str, date_dir, use_ai)
    return True


def main():
    use_ai = '--ai' in sys.argv
    raw_args = [a for a in sys.argv[1:] if a != '--ai']

    dates = raw_args if raw_args else [datetime.now().strftime('%Y-%m-%d')]

    mode = 'AI' if use_ai else '模板'
    print(f"=== 资金流向视频生成（{mode}模式） ===")
    print(f"将处理 {len(dates)} 个日期: {', '.join(dates)}")

    success_count = 0
    for date_str in dates:
        if process_date(date_str, use_ai):
            success_count += 1

    print(f"\n{'=' * 70}")
    print(f"完成！成功处理 {success_count}/{len(dates)} 个日期")
    print(f"输出目录: output/YYYY-MM-DD/")
    print(f"数据目录: data/YYYY-MM-DD/")
    print(f"{'=' * 70}")


if __name__ == '__main__':
    main()
