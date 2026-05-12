import pandas as pd
import os
from config import PROJECT_ROOT


# 同花顺行业资金流: https://data.10jqka.com.cn/funds/hyzjl/
# AKShare 行业资金流: ak.stock_fund_flow_industry(symbol="即时")  (降级方案)

THS_INDUSTRY_URL = "https://data.10jqka.com.cn/funds/hyzjl/"
THS_CONCEPT_URL = "https://data.10jqka.com.cn/funds/gnzjl/"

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


def _ths_scrape_table(page, seen_names):
    items = page.evaluate("""() => {
        const rows = document.querySelectorAll('table tbody tr');
        return Array.from(rows).map(tr => {
            const nameEl = tr.querySelector('td:nth-child(2) a');
            const netEl = tr.querySelector('td:nth-child(7)');
            if (nameEl && netEl) {
                const net = parseFloat(netEl.textContent.trim());
                return {
                    name: nameEl.textContent.trim(),
                    net: isNaN(net) ? null : net
                };
            }
            return null;
        }).filter(Boolean);
    }""")
    result = []
    for item in items:
        if item["name"] and item["name"] not in seen_names:
            seen_names.add(item["name"])
            result.append(item)
    return result


def _ths_fetch_industry():
    from playwright.sync_api import sync_playwright

    page_data = None

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=["--disable-blink-features=AutomationControlled", "--no-sandbox"],
            )
            context = browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                viewport={"width": 1920, "height": 1080},
                locale="zh-CN",
            )
            page = context.new_page()
            page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined });')

            page.goto(THS_INDUSTRY_URL, timeout=60000)
            page.wait_for_timeout(3000)

            total_pages = 1
            try:
                info_text = page.evaluate('() => { const el = document.querySelector(".page_info"); return el ? el.textContent : null; }')
                if info_text and "/" in info_text:
                    total_pages = int(info_text.split("/")[1].strip())
            except Exception:
                pass

            seen = set()
            all_items = []
            for pn in range(1, total_pages + 1):
                if pn > 1:
                    links = page.query_selector_all(".J-ajax-page a.changePage")
                    for link in links:
                        attr = link.get_attribute("page")
                        if attr == str(pn):
                            link.click()
                            page.wait_for_timeout(2000)
                            break

                all_items.extend(_ths_scrape_table(page, seen))
            page_data = all_items

            browser.close()
    except Exception as e:
        print(f"  同花顺行业板块拉取失败: {e}")

    return page_data


def _ths_scrape_concept_table(page, seen_names):
    items = page.evaluate("""() => {
        const rows = document.querySelectorAll('table tbody tr');
        return Array.from(rows).map(tr => {
            const nameEl = tr.querySelector('td:nth-child(2) a');
            const netEl = tr.querySelector('td:nth-child(7)');
            if (nameEl && netEl) {
                const net = parseFloat(netEl.textContent.trim());
                return {
                    name: nameEl.textContent.trim(),
                    net: isNaN(net) ? null : net
                };
            }
            return null;
        }).filter(Boolean);
    }""")
    result = []
    for item in items:
        if item["name"] and item["name"] not in seen_names:
            seen_names.add(item["name"])
            result.append(item)
    return result


def _ths_fetch_concept():
    from playwright.sync_api import sync_playwright

    page_data = None

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=["--disable-blink-features=AutomationControlled", "--no-sandbox"],
            )
            context = browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                viewport={"width": 1920, "height": 1080},
                locale="zh-CN",
            )
            page = context.new_page()
            page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined });')

            page.goto(THS_CONCEPT_URL, timeout=60000)
            page.wait_for_timeout(3000)

            total_pages = 1
            try:
                info_text = page.evaluate('() => { const el = document.querySelector(".page_info"); return el ? el.textContent : null; }')
                if info_text and "/" in info_text:
                    total_pages = int(info_text.split("/")[1].strip())
            except Exception:
                pass

            seen = set()
            all_items = []
            for pn in range(1, total_pages + 1):
                if pn > 1:
                    links = page.query_selector_all(".J-ajax-page a.changePage")
                    for link in links:
                        attr = link.get_attribute("page")
                        if attr == str(pn):
                            link.click()
                            page.wait_for_timeout(2000)
                            break

                all_items.extend(_ths_scrape_concept_table(page, seen))
            page_data = all_items

            browser.close()
    except Exception as e:
        print(f"  同花顺概念板块拉取失败: {e}")

    return page_data


def fetch_akshare_industry():
    import akshare as ak

    try:
        raw = ak.stock_fund_flow_industry(symbol="即时")
        if raw is not None and not raw.empty:
            df = raw.rename(columns={"行业": "名称"})
            result = df[["名称", "净额"]].copy()
            print(f"  AKShare 行业板块获取成功: {len(result)} 条")
            return result
    except Exception as e:
        print(f"  AKShare 行业板块获取失败: {e}")

    return None


def fetch_akshare_concept():
    import akshare as ak

    try:
        raw = ak.stock_fund_flow_concept(symbol="即时")
        if raw is not None and not raw.empty:
            df = raw.rename(columns={"概念": "名称"})
            result = df[["名称", "净额"]].copy()
            print(f"  AKShare 概念板块获取成功: {len(result)} 条")
            return result
    except Exception as e:
        print(f"  AKShare 概念板块获取失败: {e}")

    return None


def fetch_primary_data(sector_type="industry"):
    """Fetch primary sector data.

    Args:
        sector_type: "industry" or "concept"

    Returns:
        DataFrame with columns: 名称, 净额
    """
    if sector_type == "concept":
        print("  [数据源] 尝试同花顺概念资金流...")
        data = _ths_fetch_concept()
        if data and len(data) > 5:
            df = pd.DataFrame(data).rename(columns={"name": "名称", "net": "净额"})
            print(f"  [数据源] 同花顺 ✓ ({len(df)} 条)")
            return df

        print("  [数据源] 同花顺不可用，降级到 AKShare 概念...")
        df = fetch_akshare_concept()
        if df is not None:
            print(f"  [数据源] AKShare 降级 ✓ ({len(df)} 条)")
        return df
    else:
        print("  [数据源] 尝试同花顺行业资金流...")
        data = _ths_fetch_industry()
        if data and len(data) > 5:
            df = pd.DataFrame(data).rename(columns={"name": "名称", "net": "净额"})
            print(f"  [数据源] 同花顺 ✓ ({len(df)} 条)")
            return df

        print("  [数据源] 同花顺不可用，降级到 AKShare...")
        df = fetch_akshare_industry()
        if df is not None:
            print(f"  [数据源] AKShare 降级 ✓ ({len(df)} 条)")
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


def fetch_industry_top_bottom(df=None):
    return fetch_sectors_top_bottom(df, sector_type="industry")


def fetch_concept_top_bottom(df=None):
    return fetch_sectors_top_bottom(df, sector_type="concept")


def fetch_sectors_top_bottom(df=None, sector_type="industry"):
    """Fetch target sectors (specified list, no Top10).

    Args:
        df: optional DataFrame with 名称, 净额 columns
        sector_type: "industry" or "concept"

    Returns:
        list of sector dicts with name, net, color, source, rank_group
    """
    if df is None or df.empty:
        df = fetch_primary_data(sector_type)
    if df is None or df.empty:
        print(f"  [fetch] {sector_type} 板块数据为空")
        return []

    target_list = TARGET_INDUSTRIES if sector_type == "industry" else TARGET_CONCEPTS
    df = df[df["名称"].isin(target_list)]

    if df.empty:
        print(f"  [fetch] 指定{len(target_list)}个板块无数据")
        return []

    inflow_df = df[df["净额"] >= 0].sort_values("净额", ascending=False)
    outflow_df = df[df["净额"] < 0].sort_values("净额", ascending=True)

    sectors = []

    for i, (_, row) in enumerate(inflow_df.iterrows()):
        color = COLOR_PALETTE[i % len(COLOR_PALETTE)]
        sectors.append({
            "name": row["名称"],
            "net": round(float(row["净额"]), 2),
            "color": color,
            "source": sector_type,
            "rank_group": "inflow",
        })

    for i, (_, row) in enumerate(outflow_df.iterrows()):
        ci = (len(COLOR_PALETTE) // 2 + i) % len(COLOR_PALETTE)
        color = COLOR_PALETTE[ci]
        sectors.append({
            "name": row["名称"],
            "net": round(float(row["净额"]), 2),
            "color": color,
            "source": sector_type,
            "rank_group": "outflow",
        })

    type_label = "行业" if sector_type == "industry" else "概念"
    inflow_count = len(inflow_df)
    outflow_count = len(outflow_df)
    print(f"  [fetch] 指定{len(target_list)}个 → 净流入 {inflow_count} + 净流出 {outflow_count} = {len(sectors)} 个{type_label}板块")

    if sectors:
        if inflow_count > 0:
            print(f"  [fetch] 流入 1st={sectors[0]['name']} {sectors[0]['net']:+.1f}亿")
        if outflow_count > 0:
            print(f"  [fetch] 流出 1st={sectors[inflow_count]['name']} {sectors[inflow_count]['net']:+.1f}亿")

    return sectors


def fetch_historical_sectors(date_str, sector_type="industry"):
    import akshare as ak

    target_date = pd.Timestamp(date_str).date()

    if sector_type == "concept":
        return fetch_historical_concept(date_str)

    try:
        all_df = ak.stock_fund_flow_industry(symbol="即时")
        if all_df is not None and not all_df.empty:
            industry_names = all_df["行业"].tolist()
        else:
            print("  [历史] 无法获取行业列表")
            return _fallback_results(date_str)
    except Exception as e:
        print(f"  [历史] 获取行业列表失败: {e}")
        return _fallback_results(date_str)

    results = []
    success = 0
    for name in industry_names:
        try:
            hist = ak.stock_sector_fund_flow_hist(symbol=name)
            if hist is not None and not hist.empty:
                filtered = hist[hist["日期"] == target_date]
                if not filtered.empty:
                    net = float(filtered["主力净流入-净额"].iloc[0]) / 1e8
                    results.append({
                        "name": name,
                        "matched_name": name,
                        "net": round(net, 2),
                        "source": "hist_industry",
                    })
                    success += 1
        except Exception:
            continue

    print(f"  [历史] 成功 {success}/{len(industry_names)} 个行业板块")

    if not results:
        return _fallback_results(date_str)

    results.sort(key=lambda x: x["net"], reverse=True)
    top_inflow = [r for r in results if r["net"] >= 0][:TOP_COUNT]
    top_outflow = [r for r in results if r["net"] < 0][-TOP_COUNT:][::-1]

    combined = top_inflow + top_outflow

    return combined


def fetch_historical_concept(date_str):
    import akshare as ak

    target_date = pd.Timestamp(date_str).date()

    try:
        all_df = ak.stock_fund_flow_concept(symbol="即时")
        if all_df is not None and not all_df.empty:
            concept_names = all_df["概念"].tolist()
        else:
            print("  [历史] 无法获取概念列表")
            return _fallback_results(date_str)
    except Exception as e:
        print(f"  [历史] 获取概念列表失败: {e}")
        return _fallback_results(date_str)

    results = []
    success = 0
    for name in concept_names:
        try:
            hist = ak.stock_concept_fund_flow_hist(symbol=name)
            if hist is not None and not hist.empty:
                filtered = hist[hist["日期"] == target_date]
                if not filtered.empty:
                    net = float(filtered["主力净流入-净额"].iloc[0]) / 1e8
                    results.append({
                        "name": name,
                        "matched_name": name,
                        "net": round(net, 2),
                        "source": "hist_concept",
                    })
                    success += 1
        except Exception:
            continue

    print(f"  [历史] 成功 {success}/{len(concept_names)} 个概念板块")

    if not results:
        return _fallback_results(date_str)

    results.sort(key=lambda x: x["net"], reverse=True)
    top_inflow = [r for r in results if r["net"] >= 0][:TOP_COUNT]
    top_outflow = [r for r in results if r["net"] < 0][-TOP_COUNT:][::-1]

    combined = top_inflow + top_outflow

    print(f"  [历史] 净流入 TOP{len(top_inflow)} + 净流出 TOP{len(top_outflow)} = {len(combined)} 个")

    return combined


def _fallback_results(date_str):
    print(f"  [历史] {date_str} 无历史行业数据")
    return []


def fetch_comparison_data(date_str):
    from datetime import datetime
    today = datetime.now().strftime('%Y-%m-%d')
    sources = {}

    cache_path = os.path.join(PROJECT_ROOT, 'data', date_str, 'sectors.csv')
    if os.path.isfile(cache_path):
        df = pd.read_csv(cache_path)
        sources['缓存'] = [{"name": r["name"], "net": float(r["net"]), "source": "cache"}
                         for _, r in df.iterrows()]

    try:
        ths_data = _ths_fetch_industry()
        if ths_data:
            sources['同花顺'] = [{"name": d["name"], "net": d["net"], "source": "ths_industry"}
                               for d in ths_data]
    except Exception as e:
        print(f"  同花顺对比数据获取失败: {e}")

    try:
        akshare_df = fetch_akshare_industry()
        if akshare_df is not None and not akshare_df.empty:
            src_label = "AKShare实时" if date_str == today else "AKShare历史"
            sectors = fetch_top_sectors(akshare_df, top_n=TOP_COUNT * 2)
            sources[src_label] = sectors
    except Exception as e:
        print(f"  AKShare 对比数据获取失败: {e}")

    all_names = set()
    for src_data in sources.values():
        for item in src_data:
            all_names.add(item["name"])

    merged = []
    for name in sorted(all_names):
        entry = {"name": name, "values": {}}
        for src_label, src_data in sources.items():
            for item in src_data:
                if item["name"] == name:
                    entry["values"][src_label] = item["net"]
                    break
        merged.append(entry)

    return {"sources": sources, "merged": merged}


def save_daily_data(sectors_info, date_str, sector_type="industry"):
    date_dir = os.path.join(PROJECT_ROOT, "data", date_str)
    os.makedirs(date_dir, exist_ok=True)
    type_suffix = "" if sector_type == "industry" else f"_{sector_type}"
    pd.DataFrame(sectors_info).to_csv(os.path.join(date_dir, f"sectors{type_suffix}.csv"), index=False, encoding="utf-8-sig")
    print(f"  数据已保存到 {date_dir}/sectors{type_suffix}.csv")


def fetch_all_sectors(sector_type="industry"):
    """同时获取行业+概念板块数据，用于事件分析"""
    if sector_type == "industry":
        industry_df = fetch_primary_data("industry")
        concept_df = fetch_primary_data("concept")
    else:
        industry_df = fetch_primary_data("industry")
        concept_df = fetch_primary_data("concept")
    
    industry_sectors = []
    if industry_df is not None and not industry_df.empty:
        industry_sectors = fetch_sectors_top_bottom(industry_df, sector_type="industry")
    
    concept_sectors = []
    if concept_df is not None and not concept_df.empty:
        concept_sectors = fetch_sectors_top_bottom(concept_df, sector_type="concept")
    
    return industry_sectors, concept_sectors
