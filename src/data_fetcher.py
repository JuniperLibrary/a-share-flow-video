import pandas as pd
import os
from config import PROJECT_ROOT

# 东方财富资金流向数据
# 实时 API: https://push2.eastmoney.com/api/qt/clist/get
# 网页数据: https://data.eastmoney.com/fundflow/hy.html

# 指定拉取的热门行业板块
TARGET_INDUSTRIES = [
    "半导体",
    "自动化设备",
    "通信设备",
    "消费电子",
    "军工电子",
    "航天航空",
    "电池",
    "光伏设备",
    "电网设备",
    "能源金属",
    "有色金属",
    "小金属",
    "贵金属",
    "石油行业",
    "医药生物",
    "化学制药",
    "白酒",
    "银行",
    "软件开发",
    "通信服务",
]

# 指定拉取的热门概念板块
TARGET_CONCEPTS = [
    "AI应用",
    "AI智能体",
    "DeepSeek概念",
    "人形机器人",
    "商业航天",
    "卫星导航",
    "共封装光学(CPO)",
    "铜缆高速连接",
    "存储芯片",
    "第三代半导体",
    "先进封装",
    "国家大基金持股",
    "光伏概念",
    "储能",
    "固态电池",
    "稀土永磁",
    "黄金概念",
    "创新药",
    "国产替代",
    "算力租赁",
]


# ── 东方财富 H5 资金流 (curl_cffi 绕过 WAF) ──────────────────────

def _fetch_em_sectors(sector_type="industry"):
    """Fetch all sectors from East Money H5 API (主力净流入 f62).
    
    Uses curl_cffi to impersonate Chrome TLS fingerprint and bypass WAF.
    Endpoint: https://emdatah5.eastmoney.com/dc/ZJLX/getZDYLBData
    """
    try:
        from curl_cffi import requests as cffi_requests
    except ImportError:
        print("  [警告] 未安装 curl_cffi，请运行: pip install curl_cffi")
        return None

    label = "行业" if sector_type == "industry" else "概念"
    fs = "m:90+t:2" if sector_type == "industry" else "m:90+t:3"
    
    url = "https://emdatah5.eastmoney.com/dc/ZJLX/getZDYLBData"
    params = {
        "fields": "f12,f14,f62",
        "pn": 1,
        "pz": 500,
        "fid": "f62",
        "po": 1,
        "fs": fs,
        "ut": "b2884a393a59ad64002292a3e90d46a5",
    }
    headers = {
        "Referer": "https://emdatah5.eastmoney.com/dc/zjlx/index",
    }

    try:
        resp = cffi_requests.get(url, params=params, headers=headers, impersonate="chrome120", timeout=15)
        resp.raise_for_status()
        data = resp.json()

        if data.get("data") and data["data"].get("diff"):
            diffs = data["data"]["diff"]
            rows = []
            for item in diffs:
                name = item.get("f14", "")
                net_yuan = item.get("f62")
                if name and net_yuan is not None and net_yuan != 0:
                    rows.append({"名称": name, "净额": round(float(net_yuan) / 1e8, 2)})
            if rows:
                df = pd.DataFrame(rows)
                print(f"  [东方财富 H5] {label}板块获取成功: {len(df)} 条")
                return df
    except Exception as e:
        print(f"  [东方财富 H5] {label}板块获取失败: {e}")
    return None


# ── 统一入口 ─────────────────────────────────────────────────────

def fetch_primary_data(sector_type="industry"):
    """Fetch primary sector data from East Money.

    Args:
        sector_type: "industry" or "concept"

    Returns:
        DataFrame with columns: 名称, 净额 (单位: 亿)
    """
    label = "行业" if sector_type == "industry" else "概念"
    print(f"  [数据源] 获取东方财富{label}资金流...")
    df = _fetch_em_sectors(sector_type)
    if df is not None and not df.empty:
        print(f"  [数据源] 东方财富 OK ({len(df)} 条)")
    return df


COLOR_PALETTE = [
    "#00F0FF",
    "#FFB347",
    "#7AA2FF",
    "#00FFA8",
    "#FF6B8A",
    "#FFD700",
    "#BB9AF7",
    "#FF7B7B",
    "#9ECE6A",
    "#7DCFFF",
    "#FF9E64",
    "#89DCEB",
]


MIN_SECTOR_COUNT = 20  # 最少展示板块数，不足时自动补充热门板块


def fetch_industry_top_bottom(df=None):
    return fetch_sectors_top_bottom(df, sector_type="industry")


def fetch_concept_top_bottom(df=None):
    return fetch_sectors_top_bottom(df, sector_type="concept")


def fetch_sectors_top_bottom(df=None, sector_type="industry"):
    """Fetch target sectors from the specified list.

    If matched sectors < MIN_SECTOR_COUNT, auto-fill with hot sectors
    sorted by absolute net flow.

    Args:
        df: optional DataFrame with 名称, 净额 columns
        sector_type: "industry" or "concept"

    Returns:
        list of sector dicts with name, net, color, source, rank_group, is_auto_fill
    """
    if df is None or df.empty:
        df = fetch_primary_data(sector_type)
    if df is None or df.empty:
        print(f"  [fetch] {sector_type} 板块数据为空")
        return []

    target_list = TARGET_INDUSTRIES if sector_type == "industry" else TARGET_CONCEPTS
    matched = df[df["名称"].isin(target_list)].copy()
    matched["_is_auto_fill"] = False

    # Auto-fill if not enough matched sectors
    if len(matched) < MIN_SECTOR_COUNT:
        remaining = df[~df["名称"].isin(target_list)].copy()
        remaining["_is_auto_fill"] = True
        remaining["abs_net"] = remaining["净额"].abs()
        remaining = remaining.sort_values("abs_net", ascending=False)
        needed = MIN_SECTOR_COUNT - len(matched)
        fill = remaining.head(needed).drop(columns=["abs_net"])
        df_combined = pd.concat([matched, fill], ignore_index=True)
        print(f"  [fetch] 指定{len(target_list)}个匹配{len(matched)}个，自动补充{len(fill)}个热门板块")
    else:
        df_combined = matched
        print(f"  [fetch] 指定{len(target_list)}个匹配{len(matched)}个，无需补充")

    inflow_df = df_combined[df_combined["净额"] >= 0].sort_values("净额", ascending=False)
    outflow_df = df_combined[df_combined["净额"] < 0].sort_values("净额", ascending=True)

    sectors = []

    for i, (_, row) in enumerate(inflow_df.iterrows()):
        color = COLOR_PALETTE[i % len(COLOR_PALETTE)]
        sectors.append({
            "name": row["名称"],
            "net": round(float(row["净额"]), 2),
            "color": color,
            "source": "eastmoney",
            "rank_group": "inflow",
            "is_auto_fill": bool(row.get("_is_auto_fill", False)),
        })

    for i, (_, row) in enumerate(outflow_df.iterrows()):
        ci = (len(COLOR_PALETTE) // 2 + i) % len(COLOR_PALETTE)
        color = COLOR_PALETTE[ci]
        sectors.append({
            "name": row["名称"],
            "net": round(float(row["净额"]), 2),
            "color": color,
            "source": "eastmoney",
            "rank_group": "outflow",
            "is_auto_fill": bool(row.get("_is_auto_fill", False)),
        })

    type_label = "行业" if sector_type == "industry" else "概念"
    inflow_count = len(inflow_df)
    outflow_count = len(outflow_df)
    print(f"  [fetch] 东方财富 | 指定{len(target_list)}个 -> 净流入 {inflow_count} + 净流出 {outflow_count} = {len(sectors)} 个{type_label}板块")

    if sectors:
        if inflow_count > 0:
            print(f"  [fetch] 流入 1st={sectors[0]['name']} {sectors[0]['net']:+.1f}亿")
        if outflow_count > 0:
            print(f"  [fetch] 流出 1st={sectors[inflow_count]['name']} {sectors[inflow_count]['net']:+.1f}亿")

    return sectors


def fetch_historical_sectors(date_str, sector_type="industry"):
    """Fetch historical sector data from cache."""
    print(f"  [历史] 东方财富仅提供实时数据，请检查 data/{date_str}/ 缓存")
    return []


def fetch_historical_concept(date_str):
    """Fetch historical concept data from cache."""
    print(f"  [历史] 东方财富仅提供实时数据，请检查 data/{date_str}/ 缓存")
    return []


def save_daily_data(sectors_info, date_str, sector_type="industry"):
    """Save sector data to CSV.

    Filename pattern: sectors_{sector_type}.csv
    e.g. sectors_industry.csv, sectors_concept.csv
    """
    date_dir = os.path.join(PROJECT_ROOT, "data", date_str)
    os.makedirs(date_dir, exist_ok=True)
    type_suffix = "" if sector_type == "industry" else f"_{sector_type}"
    filename = f"sectors{type_suffix}.csv"
    pd.DataFrame(sectors_info).to_csv(os.path.join(date_dir, filename), index=False, encoding="utf-8-sig")
    print(f"  数据已保存到 {date_dir}/{filename}")


def fetch_all_sectors(sector_type="industry"):
    """同时获取行业+概念板块数据，用于事件分析"""
    industry_df = fetch_primary_data("industry")
    concept_df = fetch_primary_data("concept")

    industry_sectors = []
    if industry_df is not None and not industry_df.empty:
        industry_sectors = fetch_sectors_top_bottom(industry_df, sector_type="industry")

    concept_sectors = []
    if concept_df is not None and not concept_df.empty:
        concept_sectors = fetch_sectors_top_bottom(concept_df, sector_type="concept")

    return industry_sectors, concept_sectors
