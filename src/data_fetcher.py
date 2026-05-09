import pandas as pd
import os
from config import PROJECT_ROOT, target_sectors


# ═══════════════════════════════════════════════════════════════
# 目标板块 → 同花顺名称映射（概念/行业双源）
# ═══════════════════════════════════════════════════════════════
# 同花顺概念资金: https://data.10jqka.com.cn/funds/gnzjl/
# 同花顺行业资金: https://data.10jqka.com.cn/funds/hyzjl/
# 数据列: 主力净流入(亿)

SECTOR_NAME_MAP = {
    "机器人":    [("concept", "机器人概念")],
    "光纤概念":   [("concept", "光纤概念")],
    "白酒":     [("industry", "白酒")],
    "光伏概念":   [("concept", "光伏概念")],
    "稀土永磁":   [("concept", "稀土永磁")],
    "AI应用":   [("concept", "AI应用")],
    "CPO":     [("concept", "共封装光学(CPO)")],
    "商业航天":   [("concept", "商业航天")],
    "军工":     [("concept", "军工")],
    "电池":     [("industry", "电池")],
    "半导体": [("industry", "半导体")],
    "有色金属": [("concept", "有色金属")],
    "贵金属": [("concept", "贵金属")],
    "光伏设备": [("industry", "光伏设备")],
    "银行": [("industry", "银行")],
    "消费电子": [("concept", "消费电子")],
    "通信设备": [("industry", "通信设备")],
}

KEYWORD_MAP = {
    "机器人":  ["机器人"], "光纤概念": ["光纤"], "白酒": ["白酒"],
    "光伏概念": ["光伏"], "稀土永磁": ["稀土"], "AI应用": ["AI", "人工智能"],
    "CPO": ["CPO", "光通信"], "商业航天": ["航天"], "军工": ["军工", "国防"],
    "电池": ["电池"],     "半导体": ["半导体"],
    "有色金属": ["有色金属", "工业金属", "小金属"],
    "贵金属": ["贵金属"],
    "光伏设备": ["光伏设备"],
    "银行": ["银行"],
    "消费电子": ["消费电子"],
    "通信设备": ["通信设备"],
}

THS_HIST_MAP = {
    "机器人": "机器人概念", "光纤概念": "光纤概念", "白酒": "白酒",
    "光伏概念": "光伏概念", "稀土永磁": "稀土永磁", "AI应用": "AI应用",
    "CPO": "共封装光学(CPO)", "商业航天": "商业航天",
    "军工": "军工", "电池": "电池",     "半导体": "半导体",
    "有色金属": "有色金属",
    "贵金属": "贵金属",
    "光伏设备": "光伏设备",
    "银行": "银行",
    "消费电子": "消费电子",
    "通信设备": "通信设备",
}

# 同花顺页面 URL
THS_URLS = {
    "concept": "https://data.10jqka.com.cn/funds/gnzjl/",
    "industry": "https://data.10jqka.com.cn/funds/hyzjl/",
}


def _ths_scrape_table(page, seen_names):
    """从当前页面提取表格数据"""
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


def _ths_fetch_all():
    """使用 Playwright 一次性拉取同花顺概念+行业数据

    Returns:
        (concept_data, industry_data)，每个是 [{name, net}] 或 None
    """
    from playwright.sync_api import sync_playwright

    concept_data = None
    industry_data = None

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

            for sector_type in ["concept", "industry"]:
                url = THS_URLS[sector_type]
                page.goto(url, timeout=60000)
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

                if sector_type == "concept":
                    concept_data = all_items
                else:
                    industry_data = all_items

            browser.close()
    except Exception as e:
        print(f"  Playwright 拉取失败: {e}")

    return concept_data, industry_data


def fetch_industry_flow():
    _, data = _ths_fetch_all()
    if data is None:
        return None
    df = pd.DataFrame(data)
    df.rename(columns={"name": "名称", "net": "主力净流入"}, inplace=True)
    return df


def fetch_concept_flow():
    data, _ = _ths_fetch_all()
    if data is None:
        return None
    df = pd.DataFrame(data)
    df.rename(columns={"name": "名称", "net": "主力净流入"}, inplace=True)
    return df


def match_sectors(target_list=None, concept_df=None, industry_df=None):
    if target_list is None:
        target_list = target_sectors

    # 单次 Playwright 会话拉取概念+行业数据
    if concept_df is None or industry_df is None:
        c_data, i_data = _ths_fetch_all()
        if concept_df is None and c_data is not None:
            concept_df = pd.DataFrame(c_data).rename(columns={"name": "名称", "net": "主力净流入"})
        if industry_df is None and i_data is not None:
            industry_df = pd.DataFrame(i_data).rename(columns={"name": "名称", "net": "主力净流入"})

    combined = []
    seen = set()

    if industry_df is not None and not industry_df.empty:
        for _, row in industry_df.iterrows():
            name = row.get("名称", "")
            if name and name not in seen:
                seen.add(name)
                combined.append({"名称": name, "主力净流入": row.get("主力净流入", 0), "来源层级": "industry"})

    if concept_df is not None and not concept_df.empty:
        for _, row in concept_df.iterrows():
            name = row.get("名称", "")
            if name and name not in seen:
                seen.add(name)
                combined.append({"名称": name, "主力净流入": row.get("主力净流入", 0), "来源层级": "concept"})

    if not combined:
        return [{"name": t, "matched_name": t, "net": -35.0, "source": "estimated"} for t in target_list]

    results = []
    for target in target_list:
        match = _match_in_list(target, combined)
        if match is not None:
            net, matched_name = match
            src = "estimated"
            for item in combined:
                if item["名称"] == matched_name:
                    src = item["来源层级"]
                    break
            results.append({"name": target, "matched_name": matched_name, "net": round(net, 2), "source": src})
        else:
            results.append({"name": target, "matched_name": target, "net": -35.0, "source": "estimated"})

    return results


def _match_in_list(target, items):
    """在 items 列表中按优先级匹配 target

    优先级:
      1. SECTOR_NAME_MAP 精确名称匹配
      2. KEYWORD_MAP 关键字匹配
      3. 名称包含匹配

    Returns: (主力净流入亿, 匹配名称) 或 None
    """
    candidates = SECTOR_NAME_MAP.get(target, [])
    for _stype, cname in candidates:
        for item in items:
            if item["名称"] == cname:
                return item["主力净流入"], item["名称"]

    keywords = KEYWORD_MAP.get(target, [])
    for kw in keywords:
        for item in items:
            if kw in item["名称"]:
                return item["主力净流入"], item["名称"]

    for item in items:
        if target in item["名称"] or item["名称"] in target:
            return item["主力净流入"], item["名称"]

    return None


def fetch_historical_data(date_str):
    """获取指定日期的板块历史主力净流入（通过 AKShare 同花顺回退）"""
    results = []
    target_date = pd.Timestamp(date_str).date()
    success = 0

    for target in target_sectors:
        try:
            import akshare as ak
            cname = THS_HIST_MAP.get(target)
            if cname:
                df = ak.stock_concept_fund_flow_hist(symbol=cname)
                if df is not None and not df.empty:
                    filtered = df[df["日期"] == target_date]
                    if not filtered.empty:
                        net = float(filtered["主力净流入-净额"].iloc[0]) / 1e8
                        results.append({"name": target, "matched_name": cname, "net": round(net, 2), "source": "hist_concept"})
                        success += 1
                        continue
        except Exception:
            pass
        results.append({"name": target, "matched_name": target, "net": -35.0, "source": "estimated"})

    print(f"  历史数据: {success}/{len(target_sectors)} 个板块成功")
    return results


# ═══════════════════════════════════════════════════════════════
# AKShare 实时数据获取（替代 Playwright 爬虫）
# ═══════════════════════════════════════════════════════════════
# akshare.stock_fund_flow_concept(symbol="即时")  → 387 个概念板块
# akshare.stock_fund_flow_industry(symbol="即时") → 90 个行业板块
# ═══════════════════════════════════════════════════════════════


def fetch_akshare_data():
    """通过 AKShare 拉取概念+行业资金流向数据。

    Returns:
        (concept_df, industry_df) — 各含 ['名称', '主力净流入'] 列，失败时为 None
    """
    import akshare as ak

    concept_df = None
    industry_df = None

    try:
        raw = ak.stock_fund_flow_concept(symbol="即时")
        if raw is not None and not raw.empty:
            concept_df = raw.rename(columns={"行业": "名称", "净额": "主力净流入"})[["名称", "主力净流入"]]
            print(f"  AKShare 概念板块获取成功: {len(concept_df)} 条")
    except Exception as e:
        print(f"  AKShare 概念板块获取失败: {e}")

    try:
        raw = ak.stock_fund_flow_industry(symbol="即时")
        if raw is not None and not raw.empty:
            industry_df = raw.rename(columns={"行业": "名称", "净额": "主力净流入"})[["名称", "主力净流入"]]
            print(f"  AKShare 行业板块获取成功: {len(industry_df)} 条")
    except Exception as e:
        print(f"  AKShare 行业板块获取失败: {e}")

    return concept_df, industry_df


def save_daily_data(sectors_info, date_str):
    """保存板块数据到本地 CSV"""
    date_dir = os.path.join(PROJECT_ROOT, "data", date_str)
    os.makedirs(date_dir, exist_ok=True)
    pd.DataFrame(sectors_info).to_csv(os.path.join(date_dir, "sectors.csv"), index=False, encoding="utf-8-sig")
    print(f"  数据已保存到 {date_dir}/")
