import sys
import os
import warnings
import pandas as pd
from datetime import datetime
from config import PROJECT_ROOT, target_sectors, SESSION_CONFIGS
from data_fetcher import fetch_akshare_data, match_sectors, fetch_historical_data, save_daily_data
from video_generator import generate_video
from copy_generator import generate_copywriting, generate_copywriting_ai

warnings.filterwarnings('ignore')


def print_sectors_table(sectors_info):
    size = len(sectors_info)
    print()
    print("=" * 70)
    print(f"{'板块':<12} | {'匹配名称':<20} | {'主力净流入(亿)':>10} | {'趋势':>6} | {'来源':<10}")
    print("-" * 70)
    for info in sectors_info:
        name = info['name']
        matched = info['matched_name']
        net = info['net']
        trend = '↑ 净流入' if net > 0 else '↓ 净流出'
        source = info['source']
        print(f"{name:<12} | {matched:<20} | {net:>10.2f} | {trend:>6} | {source:<10}")
    print("=" * 70)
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


def _generate_all(sectors_info, date_str, date_dir, sessions, use_ai=False):
    os.makedirs(date_dir, exist_ok=True)
    for session in sessions:
        generate_video(sectors_info, date_str, session)
        session_label = SESSION_CONFIGS[session]['title_suffix']

        copy_text = generate_copywriting_ai(sectors_info, date_str, session) if use_ai else generate_copywriting(sectors_info, date_str, session)
        suffix = '_ai' if use_ai else ''
        with open(os.path.join(date_dir, f'copy{suffix}_{session_label}.txt'), 'w', encoding='utf-8') as f:
            f.write(copy_text)
        print(f"文案已保存: copy{suffix}_{session_label}.txt")

        # 保存时段对应数据
        df = pd.DataFrame(sectors_info)
        df.to_csv(os.path.join(date_dir, f'data_{session_label}.csv'), index=False, encoding='utf-8-sig')
        print(f"数据已保存: data_{session_label}.csv")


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

    session_names = [SESSION_CONFIGS[s]['title_suffix'] for s in sessions]
    print(f"  生成时段: {' · '.join(session_names)}")

    # 优先使用本地缓存（避免重复请求AKShare）
    if os.path.exists(sectors_file):
        print(f"从本地加载 {date_str} 数据...")
        sectors_info = pd.read_csv(sectors_file).to_dict('records')
        print(f"成功匹配: {len(sectors_info)}/{len(target_sectors)} 个板块")
        print_sectors_table(sectors_info)
        _generate_all(sectors_info, date_str, date_dir, sessions, use_ai)
        return True

    # 当天 → AKShare 实时接口
    if date_str == today:
        print(f"获取 {date_str} 实时数据...")
        concept_df, industry_df = fetch_akshare_data()
        if concept_df is None and industry_df is None:
            print("错误: 无法获取板块数据")
            return False
        sectors_info = match_sectors(target_sectors, concept_df, industry_df)
        save_daily_data(sectors_info, date_str)
        print(f"成功匹配: {len(sectors_info)}/{len(target_sectors)} 个板块")
        print_sectors_table(sectors_info)
        _generate_all(sectors_info, date_str, date_dir, sessions, use_ai)
        return True

    # 历史日期 → AKShare历史接口
    print(f"尝试获取 {date_str} 历史数据...")
    sectors_info = fetch_historical_data(date_str)
    if len(sectors_info) < 5:
        print(f"错误: {date_str} 历史数据获取失败（仅获得 {len(sectors_info)} 个板块）")
        print(f"提示: 请检查网络连接，或手动下载数据到 data/{date_str}/sectors.csv")
        return False

    save_daily_data(sectors_info, date_str)
    print(f"成功匹配: {len(sectors_info)}/{len(target_sectors)} 个板块")
    print_sectors_table(sectors_info)
    _generate_all(sectors_info, date_str, date_dir, sessions, use_ai)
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
