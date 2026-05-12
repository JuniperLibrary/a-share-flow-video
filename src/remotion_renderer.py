import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

RENDERER_DIR = Path(__file__).parent / "renderer"
FPS = 30
TOTAL_FRAMES = 900

# Use local Chrome to avoid downloading Chrome Headless Shell (blocked in China)
CHROME_PATH = None
for _p in [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    os.path.join(os.environ.get("LOCALAPPDATA", ""), "Google", "Chrome", "Application", "chrome.exe"),
]:
    if os.path.isfile(_p):
        CHROME_PATH = _p
        break


def generate_dynamic_timeline_events(sectors_info: list[dict]) -> list[dict]:
    sorted_sectors = sorted(sectors_info, key=lambda x: abs(x.get("net", 0)), reverse=True)
    top_in = [s for s in sorted_sectors if s.get("net", 0) > 0][:3]
    top_out = [s for s in sorted_sectors if s.get("net", 0) < 0][:3]
    total_net = sum(s.get("net", 0) for s in sectors_info)
    inflow_count = sum(1 for s in sectors_info if s.get("net", 0) > 0)
    outflow_count = len(sectors_info) - inflow_count

    events = []

    events.append({
        "time": "09:35",
        "timeMinutes": 5,
        "sector": "市场",
        "title": "A股开盘异动",
        "description": f"资金流向{'分化明显' if inflow_count > 0 and outflow_count > 0 else '单边流入' if total_net > 0 else '单边流出'}",
        "sentiment": "positive" if total_net > 0 else "negative",
    })

    if top_in:
        s = top_in[0]
        events.append({
            "time": "10:15",
            "timeMinutes": 85,
            "sector": s["name"],
            "title": f"{s['name']}资金持续流入",
            "description": f"净流入{s['net']:.1f}亿，板块情绪升温",
            "sentiment": "positive",
        })

    if len(top_in) > 1:
        s = top_in[1]
        events.append({
            "time": "11:00",
            "timeMinutes": 130,
            "sector": s["name"],
            "title": f"{s['name']}震荡上行",
            "description": f"资金净流入{s['net']:.1f}亿",
            "sentiment": "positive",
        })

    if top_in:
        s = top_in[0]
        events.append({
            "time": "13:15",
            "timeMinutes": 225,
            "sector": s["name"],
            "title": f"{s['name']}资金加速流入",
            "description": f"净流入突破{abs(s['net']):.0f}亿",
            "sentiment": "positive",
        })

    if top_out:
        s = top_out[0]
        events.append({
            "time": "14:10",
            "timeMinutes": 310,
            "sector": s["name"],
            "title": f"{s['name']}承压调整",
            "description": f"净流出{abs(s['net']):.1f}亿，资金离场",
            "sentiment": "negative",
        })

    sentiment_desc = "偏多" if inflow_count > outflow_count else "偏空" if outflow_count > inflow_count else "均衡"
    events.append({
        "time": "14:45",
        "timeMinutes": 345,
        "sector": "市场",
        "title": f"市场情绪{sentiment_desc}",
        "description": f"净流入{inflow_count}个 vs 净流出{outflow_count}个板块",
        "sentiment": "neutral" if inflow_count == outflow_count else ("positive" if inflow_count > outflow_count else "negative"),
    })

    events.append({
        "time": "14:55",
        "timeMinutes": 355,
        "sector": "市场",
        "title": "尾盘资金动向",
        "description": f"全天合计净流入{total_net:.1f}亿" if total_net > 0 else f"全天合计净流出{abs(total_net):.1f}亿",
        "sentiment": "positive" if total_net > 0 else "negative",
    })

    return events


def generate_dynamic_ticker_items(sectors_info: list[dict]) -> list[dict]:
    sorted_by_abs = sorted(sectors_info, key=lambda x: abs(x.get("net", 0)), reverse=True)
    items = []

    items.append({"time": "09:30", "text": "A股开盘，板块资金流向实时更新"})

    for s in sorted_by_abs[:5]:
        net = s.get("net", 0)
        if net > 0:
            items.append({"time": "10:00", "text": f"{s['name']}资金净流入{net:.1f}亿，主力持续加仓"})
        else:
            items.append({"time": "10:30", "text": f"{s['name']}资金净流出{abs(net):.1f}亿，资金离场观望"})

    for s in sorted_by_abs[5:10]:
        net = s.get("net", 0)
        if net > 0:
            items.append({"time": "11:00", "text": f"{s['name']}板块资金活跃，净流入{net:.1f}亿"})
        else:
            items.append({"time": "13:30", "text": f"{s['name']}板块承压，资金净流出{abs(net):.1f}亿"})

    total_net = sum(s.get("net", 0) for s in sectors_info)
    if total_net > 0:
        items.append({"time": "14:30", "text": f"市场整体资金净流入{total_net:.1f}亿，情绪偏多"})
    else:
        items.append({"time": "14:30", "text": f"市场整体资金净流出{abs(total_net):.1f}亿，情绪偏空"})

    items.append({"time": "14:55", "text": "尾盘资金加速流动，关注主力动向"})

    return items


def render_video(
    sectors_info: list[dict],
    date_str: str,
    output_path: str,
    sector_type: str = "industry",
    events: list[dict] = None,
    timeline_events: list[dict] = None,
    ticker_items: list[dict] = None,
    format: str = "mobile",
) -> str:
    dt = datetime.strptime(date_str, "%Y-%m-%d")
    display_date = dt.strftime("%m-%d")

    type_label = "行业" if sector_type == "industry" else "概念"

    if format == "tv":
        comp_id = "BloombergVideoTV"
        w, h = 1920, 1080
    else:
        comp_id = "BloombergVideo"
        w, h = 1080, 1920

    props_dict = {
        "dateStr": date_str,
        "displayDate": display_date,
        "totalFrames": TOTAL_FRAMES,
        "sectorType": sector_type,
        "typeLabel": type_label,
        "sectors": [
            {
                "name": s["name"],
                "net": float(s["net"]),
                "color": s.get("color", "#888888"),
            }
            for s in sectors_info
        ],
        "timelineEvents": timeline_events if timeline_events else generate_dynamic_timeline_events(sectors_info),
        "tickerItems": ticker_items if ticker_items else generate_dynamic_ticker_items(sectors_info),
        "events": events if events else [],
        "format": format,
        "width": w,
        "height": h,
    }

    props = json.dumps(props_dict)

    entry = str(RENDERER_DIR / "src" / "index.ts")
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    browser_args = ["--browser-executable", CHROME_PATH] if CHROME_PATH else []

    # On Windows, npx may need shell=True or explicit .cmd extension
    if sys.platform == "win32":
        cmd = ["npx.cmd", "remotion", "render",
               entry,
               comp_id,
               output_path,
               "--props", props,
               "--overwrite",
               "--fps", str(FPS),
               "--frames", f"0-{TOTAL_FRAMES - 1}",
               "--log", "error",
        ] + browser_args
    else:
        cmd = [
            "npx", "remotion", "render",
            entry,
            comp_id,
            output_path,
            "--props", props,
            "--overwrite",
            "--fps", str(FPS),
            "--frames", f"0-{TOTAL_FRAMES - 1}",
        ] + browser_args

    print(f"[remotion] rendering {len(sectors_info)} sectors → {output_path} ({format})")
    print(f"[remotion] {TOTAL_FRAMES} frames @ {FPS}fps = {TOTAL_FRAMES / FPS:.1f}s")

    result = subprocess.run(
        cmd,
        cwd=RENDERER_DIR,
        capture_output=True,
        text=True,
        timeout=300,
    )

    if result.returncode != 0:
        print(result.stdout[-2000:] if result.stdout else "")
        print(result.stderr[-2000:] if result.stderr else "", file=sys.stderr)
        raise RuntimeError(
            f"Remotion render failed (code={result.returncode}):\n"
            f"{result.stderr[-1000:] if result.stderr else result.stdout[-1000:]}"
        )

    print(f"[remotion] done → {output_path}")
    return output_path


if __name__ == "__main__":
    test_sectors = [
        {"name": "半导体", "net": 225.5, "color": "#00BFFF"},
        {"name": "AI算力", "net": 128.3, "color": "#00FFAA"},
        {"name": "机器人", "net": 86.2, "color": "#00FFCC"},
        {"name": "证券", "net": 46.4, "color": "#FFC107"},
        {"name": "消费电子", "net": 44.1, "color": "#4caf50"},
        {"name": "IT服务", "net": -45.9, "color": "#f87171"},
        {"name": "汽车零部件", "net": -43.4, "color": "#FF6B8A"},
        {"name": "军工", "net": -28.5, "color": "#ff6b9d"},
        {"name": "光伏", "net": -22.1, "color": "#81c784"},
        {"name": "白酒", "net": -18.2, "color": "#ff9800"},
    ]
    out = "/tmp/test_industry.mp4"
    render_video(test_sectors, "2026-05-11", out, sector_type="industry")
    print(f"Test video: {out}")
