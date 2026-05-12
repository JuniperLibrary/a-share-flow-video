import os
import sys
import json
import asyncio
import queue
from datetime import datetime
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

from fastapi import FastAPI, Request, Body
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
import uvicorn
import pandas as pd

# Thread pool for running synchronous data-fetching (Playwright) off the event loop
_fetch_executor = ThreadPoolExecutor(max_workers=2)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import PROJECT_ROOT, SESSION_CONFIGS, AI_API_KEY, AI_BASE_URL, AI_MODEL
from data_fetcher import fetch_industry_top_bottom, fetch_concept_top_bottom, fetch_primary_data, fetch_historical_sectors, fetch_comparison_data, save_daily_data
from event_analyzer import analyze_all_content, get_fallback_events
from video_generator import generate_video
from copy_generator import generate_copywriting, generate_copywriting_ai
from scheduler import scheduler
from remotion_renderer import TOTAL_FRAMES

app = FastAPI(title="A股情绪流动可视化")
templates = Jinja2Templates(directory=os.path.join(os.path.dirname(__file__), "templates"))

OUTPUT_DIR = os.path.join(PROJECT_ROOT, 'output')
DATA_DIR = os.path.join(PROJECT_ROOT, 'data')
VIDEO_CONFIG_PATH = os.path.join(PROJECT_ROOT, 'web_config.json')

# 默认视频参数
DEFAULT_VIDEO_CONFIG = {
    "fps": 60,
    "width": 2160,
    "height": 3840,
}


def load_video_config():
    """读取视频配置，缺失字段使用默认值"""
    config = dict(DEFAULT_VIDEO_CONFIG)
    if os.path.isfile(VIDEO_CONFIG_PATH):
        try:
            with open(VIDEO_CONFIG_PATH, 'r') as f:
                data = json.load(f)
            if isinstance(data, dict):
                for k in DEFAULT_VIDEO_CONFIG:
                    v = data.get(k)
                    if v is not None and isinstance(v, (int, float)):
                        config[k] = int(v)
        except Exception:
            pass
    return config


def save_video_config(**kwargs):
    """合并保存视频配置"""
    current = load_video_config()
    for k in DEFAULT_VIDEO_CONFIG:
        v = kwargs.get(k)
        if v is not None:
            current[k] = int(v)
    with open(VIDEO_CONFIG_PATH, 'w') as f:
        json.dump(current, f, indent=2, ensure_ascii=False)
    return current


def get_dates():
    seen = set()
    if os.path.exists(DATA_DIR):
        for d in os.listdir(DATA_DIR):
            if os.path.isfile(os.path.join(DATA_DIR, d, 'sectors.csv')):
                seen.add(d)
    if os.path.exists(OUTPUT_DIR):
        for d in os.listdir(OUTPUT_DIR):
            if os.path.isdir(os.path.join(OUTPUT_DIR, d)):
                seen.add(d)
    return sorted(seen, reverse=True)


def get_videos(date_str):
    d = os.path.join(OUTPUT_DIR, date_str)
    if not os.path.isdir(d):
        return {}
    out = {}
    for f in os.listdir(d):
        if f.endswith('.mp4'):
            out[f.replace('.mp4', '')] = f
    return out


def get_copy(date_str):
    d = os.path.join(DATA_DIR, date_str)
    out = {'template': {}, 'ai': {}}
    if not os.path.isdir(d):
        return out
    for f in os.listdir(d):
        if f.startswith('copy_ai_') and f.endswith('.txt'):
            label = f.replace('copy_ai_', '').replace('.txt', '')
            with open(os.path.join(d, f), encoding='utf-8') as fh:
                out['ai'][label] = fh.read()
        elif f.startswith('copy_') and f.endswith('.txt'):
            label = f.replace('copy_', '').replace('.txt', '')
            with open(os.path.join(d, f), encoding='utf-8') as fh:
                out['template'][label] = fh.read()
    return out


def read_sectors(date_str):
    p = os.path.join(DATA_DIR, date_str, 'sectors.csv')
    if not os.path.isfile(p):
        return None
    df = pd.read_csv(p)
    return df.to_dict(orient='records')


def read_sectors_by_type(date_str, sector_type):
    type_suffix = "" if sector_type == "industry" else f"_{sector_type}"
    p = os.path.join(DATA_DIR, date_str, f'sectors{type_suffix}.csv')
    if not os.path.isfile(p):
        return []
    df = pd.read_csv(p)
    return df.to_dict(orient='records')


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse(request, "index.html", {
        "request": request,
        "sessions": SESSION_CONFIGS,
        "session_ids": list(SESSION_CONFIGS.keys()),
        "has_api_key": bool(AI_API_KEY),
        "default_date": datetime.now().strftime('%Y-%m-%d'),
    })


@app.get("/api/dates")
def api_dates():
    items = []
    for d in get_dates():
        v = get_videos(d)
        c = get_copy(d)
        s = read_sectors(d)
        items.append({
            "date": d,
            "videos": sorted(v.keys()),
            "sector_count": len(s) if s else 0,
            "copy_count": len(c['template']),
            "ai_count": len(c['ai']),
        })
    return {"dates": items}


@app.get("/api/data/{date_str}")
def api_data(date_str: str):
    industry_sectors = read_sectors_by_type(date_str, "industry")
    concept_sectors = read_sectors_by_type(date_str, "concept")
    v = get_videos(date_str)
    c = get_copy(date_str)
    return {
        "industry": industry_sectors,
        "concept": concept_sectors,
        "videos": v,
        "copy": c
    }


@app.get("/api/compare/{date_str}")
async def api_compare(date_str: str):
    """对比所有来源的板块资金流向数据"""
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(_fetch_executor, lambda: fetch_comparison_data(date_str))
    return JSONResponse(result)


@app.post("/api/sectors/update")
def api_sectors_update(body: dict = Body(...)):
    """手动修改板块数据后保存"""
    date_str = body.get("date")
    sectors = body.get("sectors")
    if not date_str or not sectors:
        return JSONResponse({"error": "缺少参数"}, status_code=400)
    if not isinstance(sectors, list) or len(sectors) == 0:
        return JSONResponse({"error": "板块数据为空"}, status_code=400)
    save_daily_data(sectors, date_str)
    return {"ok": True, "count": len(sectors)}


@app.post("/api/fetch")
async def api_fetch(body: dict = Body(...)):
    date_str = body.get("date", datetime.now().strftime('%Y-%m-%d'))
    force = body.get("force", False)

    async def stream():
        log_queue = queue.Queue()

        def emit(tp, text):
            log_queue.put({"type": tp, "text": text})

        def run_pipeline():
            """Run the synchronous fetch pipeline in a thread, pushing events to log_queue."""
            try:
                today = datetime.now().strftime('%Y-%m-%d')
                cache_path = os.path.join(DATA_DIR, date_str, 'sectors.csv')

                if os.path.isfile(cache_path) and not force:
                    df = pd.read_csv(cache_path)
                    emit("log", f"缓存命中，加载 {date_str} 本地数据")
                    emit("data", json.dumps({
                        "sectors": df.to_dict(orient='records'), "source": "cache"
                    }, ensure_ascii=False))
                    return

                if force:
                    emit("log", "已跳过缓存，强制从远程拉取...")
                else:
                    emit("log", "检查本地缓存中...")

                try:
                    datetime.strptime(date_str, '%Y-%m-%d')
                except ValueError:
                    emit("error", "日期格式错误")
                    return

                if date_str == today:
                    emit("log", "正在获取行业板块数据（同花顺优先）...")
                    industry_sectors = fetch_industry_top_bottom()
                    inflow_count = sum(1 for s in industry_sectors if s.get("rank_group") == "inflow")
                    outflow_count = len(industry_sectors) - inflow_count
                    emit("log", f"行业板块获取完成：净流入 {inflow_count} + 净流出 {outflow_count} = {len(industry_sectors)} 个")

                    emit("log", "正在获取概念板块数据（同花顺优先）...")
                    concept_sectors = fetch_concept_top_bottom()
                    inflow_count_c = sum(1 for s in concept_sectors if s.get("rank_group") == "inflow")
                    outflow_count_c = len(concept_sectors) - inflow_count_c
                    emit("log", f"概念板块获取完成：净流入 {inflow_count_c} + 净流出 {outflow_count_c} = {len(concept_sectors)} 个")

                    if not industry_sectors and not concept_sectors:
                        emit("error", "未获取到任何板块数据，今日可能非交易日（周末/节假日），请确认日期后重试")
                        return
                    source = "realtime"
                else:
                    emit("log", f"正在获取 {date_str} 历史行业数据...")
                    industry_sectors = fetch_historical_sectors(date_str, "industry")
                    inflow_count = sum(1 for s in industry_sectors if s.get("net", 0) >= 0)
                    outflow_count = len(industry_sectors) - inflow_count
                    emit("log", f"历史行业: {len(industry_sectors)} 个")

                    emit("log", f"正在获取 {date_str} 历史概念数据...")
                    concept_sectors = fetch_historical_sectors(date_str, "concept")
                    inflow_count_c = sum(1 for s in concept_sectors if s.get("net", 0) >= 0)
                    outflow_count_c = len(concept_sectors) - inflow_count_c
                    emit("log", f"历史概念: {len(concept_sectors)} 个")

                    if not industry_sectors and not concept_sectors:
                        emit("error", f"{date_str} 无有效交易数据，该日期可能非交易日")
                        return
                    source = "historical"

                emit("log", "保存行业数据到本地缓存...")
                save_daily_data(industry_sectors, date_str, "industry")
                emit("log", "保存概念数据到本地缓存...")
                save_daily_data(concept_sectors, date_str, "concept")
                emit("log", "数据已保存")
                emit("data", json.dumps({
                    "industry": industry_sectors,
                    "concept": concept_sectors,
                    "source": source
                }, ensure_ascii=False))
            except Exception as e:
                emit("error", str(e))
            finally:
                emit("__done__", "")

        loop = asyncio.get_event_loop()
        task = loop.run_in_executor(_fetch_executor, run_pipeline)

        while True:
            try:
                msg = log_queue.get(timeout=0.5)
                if msg["type"] == "__done__":
                    break
                yield json.dumps(msg, ensure_ascii=False) + "\n"
            except queue.Empty:
                if task.done():
                    # Drain any remaining messages after thread completes
                    while not log_queue.empty():
                        msg = log_queue.get_nowait()
                        if msg["type"] != "__done__":
                            yield json.dumps(msg, ensure_ascii=False) + "\n"
                    break
                continue

        # Re-raise any exception from the thread
        await task

    return StreamingResponse(stream(), media_type="text/event-stream")


@app.post("/api/generate")
async def api_generate(body: dict = Body(...)):
    date_str = body.get("date", datetime.now().strftime('%Y-%m-%d'))
    use_ai = body.get("copy_mode") == "ai"
    sector_type = body.get("sector_type", "industry")
    fmt = body.get("format", "mobile")

    async def stream():
        def emit(tp, text):
            return json.dumps({"type": tp, "text": text}, ensure_ascii=False) + "\n"

        try:
            type_suffix = "" if sector_type == "industry" else f"_{sector_type}"
            cache_path = os.path.join(DATA_DIR, date_str, f'sectors{type_suffix}.csv')
            if not os.path.isfile(cache_path):
                type_label = "行业" if sector_type == "industry" else "概念"
                yield emit("log", f"❌ {date_str} 无{type_label}数据，请先拉取")
                yield emit("error", f"{date_str} 无{type_label}数据，请先拉取")
                return
            sectors = pd.read_csv(cache_path).to_dict('records')
            type_label = "行业" if sector_type == "industry" else "概念"
            yield emit("log", f"✅ 已加载 {len(sectors)} 个{type_label}板块")
            yield emit("progress", f"已加载 {len(sectors)} 个{type_label}板块")

            industry_csv = os.path.join(DATA_DIR, date_str, 'sectors_industry.csv')
            concept_csv = os.path.join(DATA_DIR, date_str, 'sectors_concept.csv')

            # 根据视频类型分别读取对应数据
            if sector_type == "industry":
                industry_sectors = sectors  # 当前视频的行业板块数据
                concept_sectors = pd.read_csv(concept_csv).to_dict('records') if os.path.isfile(concept_csv) else []
                yield emit("log", f"🔍 分析行业事件（行业 {len(industry_sectors)} + 概念参考 {len(concept_sectors)}）...")
            else:
                concept_sectors = sectors  # 当前视频的概念板块数据
                industry_sectors = pd.read_csv(industry_csv).to_dict('records') if os.path.isfile(industry_csv) else []
                yield emit("log", f"🔍 分析概念事件（概念 {len(concept_sectors)} + 行业参考 {len(industry_sectors)}）...")

            if industry_sectors or concept_sectors:
                events, timeline, ticker = analyze_all_content(  # type: ignore[arg-type]
                    industry_sectors, concept_sectors, date_str)
                if events:
                    yield emit("log", f"✅ 大模型生成 {len(events)} 个市场事件")
                else:
                    yield emit("log", f"⚠️ 大模型分析失败，使用默认事件")
                    events = get_fallback_events(TOTAL_FRAMES)
            else:
                events = get_fallback_events(TOTAL_FRAMES)
                yield emit("log", f"⚠️ 无行业+概念数据，使用默认事件")

            vcfg = dict(DEFAULT_VIDEO_CONFIG)
            incoming = body.get("video_config")
            if incoming and isinstance(incoming, dict):
                for k in DEFAULT_VIDEO_CONFIG:
                    v = incoming.get(k)
                    if v is not None and isinstance(v, (int, float)):
                        vcfg[k] = int(v)
            else:
                vcfg = load_video_config()
            fmt_label = "App (9:16)" if fmt == "mobile" else "TV (16:9)"
            yield emit("log", f"🎬 视频参数: {vcfg['fps']}fps · 900 帧（1x 线性速度） · {fmt_label}")

            yield emit("log", f"▶️ 开始生成 {date_str} {type_label}全天视频 ({fmt_label})...")
            yield emit("progress", "生成视频...")
            generate_video(sectors, date_str, fps=vcfg['fps'], sector_type=sector_type, events=events, format=fmt)
            yield emit("log", f"✅ {type_label}全天视频生成完成")

            fn = generate_copywriting_ai if use_ai else generate_copywriting
            yield emit("log", f"✍️ 生成文案（{'AI' if use_ai else '模板'}模式）...")
            text = fn(sectors, date_str, 'full')
            sfx = "_ai" if use_ai else ""
            with open(os.path.join(DATA_DIR, date_str, f'copy{sfx}_全天{type_suffix}.txt'), 'w', encoding='utf-8') as f:
                f.write(text)
            yield emit("log", f"✅ 文案已保存")

            yield emit("progress", "完成")
            yield emit("done", "生成完毕")
        except Exception as e:
            yield emit("error", str(e))

    return StreamingResponse(stream(), media_type="text/event-stream")


@app.get("/api/files/{date_str}")
def api_files(date_str: str):
    return {"videos": get_videos(date_str), "copy": get_copy(date_str)}


@app.get("/api/config")
def api_config():
    vcfg = load_video_config()
    return {
        "has_api_key": bool(AI_API_KEY),
        "api_base": AI_BASE_URL,
        "model": AI_MODEL,
        "sessions": {k: v['title_suffix'] for k, v in SESSION_CONFIGS.items()},
        "video": vcfg,
    }


@app.post("/api/config")
def api_config_save(body: dict = Body(...)):
    env_path = os.path.join(PROJECT_ROOT, '.env')
    with open(env_path, 'w') as f:
        f.write(f"OPENAI_API_KEY={body.get('api_key', '')}\n")
        f.write(f"OPENAI_BASE_URL={body.get('api_base', AI_BASE_URL)}\n")
        f.write(f"AI_MODEL={body.get('model', AI_MODEL)}\n")

    # 保存视频配置
    video_kw = body.get("video", {})
    if video_kw and isinstance(video_kw, dict):
        save_video_config(**video_kw)

    return {"ok": True}


@app.post("/api/optimize-copy")
async def api_optimize_copy(body: dict = Body(...)):
    """Re-generate AI copywriting for a given date+session, save & return."""
    date_str = body.get("date")
    session = body.get("session")
    if not date_str or not session:
        return JSONResponse({"error": "缺少参数 date 或 session"}, status_code=400)
    cache_path = os.path.join(DATA_DIR, date_str, 'sectors.csv')
    if not os.path.isfile(cache_path):
        return JSONResponse({"error": f"{date_str} 无板块数据"}, status_code=400)
    if not AI_API_KEY:
        return JSONResponse({"error": "未配置 AI API Key，请在配置页设置"}, status_code=400)
    try:
        sectors = pd.read_csv(cache_path).to_dict('records')
        ai_text = generate_copywriting_ai(sectors, date_str, session)
        label = SESSION_CONFIGS[session]['title_suffix']
        with open(os.path.join(DATA_DIR, date_str, f'copy_ai_{label}.txt'), 'w', encoding='utf-8') as f:
            f.write(ai_text)
        return {"text": ai_text}
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.get("/api/scheduler")
def api_scheduler_status():
    s = scheduler.get_status()
    return {
        "enabled": s["enabled"],
        "run_time": s["run_time"],
        "last_run": s["last_run"],
        "last_status": s["last_status"],
        "next_run": s["next_run"],
        "is_running": s["is_running"],
    }


@app.post("/api/scheduler")
def api_scheduler_update(body: dict = Body(...)):
    if "enabled" in body:
        scheduler.enabled = body["enabled"]
    if "run_time" in body:
        scheduler.run_time = body["run_time"]
        if scheduler.enabled:
            scheduler.start()
    return api_scheduler_status()


@app.post("/api/scheduler/run-now")
def api_scheduler_run_now():
    if scheduler._is_running:
        return JSONResponse({"error": "任务正在运行中"}, status_code=409)
    scheduler.run_now()
    return {"ok": True, "message": "已触发立即执行"}


@app.get("/output/{date_str}/{filename}")
def serve_video(date_str: str, filename: str):
    p = os.path.join(OUTPUT_DIR, date_str, filename)
    if os.path.isfile(p):
        return FileResponse(p, media_type="video/mp4")
    return JSONResponse({"error": "not found"}, status_code=404)


def main():
    scheduler.start()
    uvicorn.run(app, host="127.0.0.1", port=8084)


if __name__ == '__main__':
    main()
