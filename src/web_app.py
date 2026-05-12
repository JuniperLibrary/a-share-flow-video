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

# Thread pool for running synchronous data-fetching off the event loop
_fetch_executor = ThreadPoolExecutor(max_workers=2)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import PROJECT_ROOT, SESSION_CONFIGS, AI_API_KEY, AI_BASE_URL, AI_MODEL, reload_ai_config
from data_fetcher import fetch_industry_top_bottom, fetch_concept_top_bottom, fetch_primary_data, fetch_historical_sectors, save_daily_data, fetch_all_sectors
from event_analyzer import analyze_all_content, get_fallback_events
from video_generator import generate_video
from copy_generator import generate_copywriting, generate_copywriting_ai
from scheduler import scheduler
from remotion_renderer import TOTAL_FRAMES

app = FastAPI(title="A股情绪流动可视化")
templates = Jinja2Templates(directory=os.path.join(os.path.dirname(__file__), "templates"))

OUTPUT_DIR = os.path.join(PROJECT_ROOT, 'output')
DATA_DIR = os.path.join(PROJECT_ROOT, 'data')

def get_dates():
    seen = set()
    if os.path.exists(DATA_DIR):
        for d in os.listdir(DATA_DIR):
            dd = os.path.join(DATA_DIR, d)
            if not os.path.isdir(dd):
                continue
            has_data = any(
                os.path.isfile(os.path.join(dd, f))
                for f in ['sectors_industry.csv', 'sectors_concept.csv']
            )
            if has_data:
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
    """Read all sector data for a date."""
    results = []
    for f in ['sectors_industry.csv', 'sectors_concept.csv']:
        p = os.path.join(DATA_DIR, date_str, f)
        if os.path.isfile(p) and os.path.getsize(p) > 0:
            try:
                df = pd.read_csv(p)
                if not df.empty:
                    results.extend(df.to_dict(orient='records'))
            except Exception:
                pass
    return results if results else None


def read_sectors_by_type(date_str, sector_type):
    type_suffix = "" if sector_type == "industry" else f"_{sector_type}"
    p = os.path.join(DATA_DIR, date_str, f'sectors{type_suffix}.csv')
    if not os.path.isfile(p) or os.path.getsize(p) == 0:
        return []
    try:
        df = pd.read_csv(p)
        if df.empty:
            return []
        return df.to_dict(orient='records')
    except Exception:
        return []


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
        ind = read_sectors_by_type(d, "industry")
        con = read_sectors_by_type(d, "concept")
        sector_count = len(ind) + len(con)
        items.append({
            "date": d,
            "videos": sorted(v.keys()),
            "sector_count": sector_count,
            "copy_count": len(c['template']),
            "ai_count": len(c['ai']),
        })
    return {"dates": items}


@app.get("/api/data/{date_str}")
def api_data(date_str: str):
    industry = read_sectors_by_type(date_str, "industry")
    concept = read_sectors_by_type(date_str, "concept")
    v = get_videos(date_str)
    c = get_copy(date_str)
    return {
        "industry": industry,
        "concept": concept,
        "videos": v,
        "copy": c
    }


@app.post("/api/fetch")
async def api_fetch(body: dict = Body(...)):
    date_str = body.get("date", datetime.now().strftime('%Y-%m-%d'))
    force = body.get("force", False)

    async def stream():
        log_queue = queue.Queue()

        def emit(tp, text):
            log_queue.put({"type": tp, "text": text})

        def run_pipeline():
            try:
                today = datetime.now().strftime('%Y-%m-%d')
                cache_path_industry = os.path.join(DATA_DIR, date_str, 'sectors.csv')
                cache_path_concept = os.path.join(DATA_DIR, date_str, 'sectors_concept.csv')

                if os.path.isfile(cache_path_industry) and os.path.isfile(cache_path_concept) and not force and os.path.getsize(cache_path_industry) > 0 and os.path.getsize(cache_path_concept) > 0:
                    try:
                        df_ind = pd.read_csv(cache_path_industry)
                        df_con = pd.read_csv(cache_path_concept)
                        if not df_ind.empty and not df_con.empty:
                            emit("log", f"缓存命中，加载 {date_str} 本地数据")
                            emit("data", json.dumps({
                                "industry": df_ind.to_dict(orient='records'),
                                "concept": df_con.to_dict(orient='records'),
                                "source": "cache"
                            }, ensure_ascii=False))
                            return
                    except Exception:
                        pass

                if force:
                    emit("log", "已跳过缓存，强制从东方财富远程拉取...")
                else:
                    emit("log", "检查东方财富本地缓存中...")

                try:
                    datetime.strptime(date_str, '%Y-%m-%d')
                except ValueError:
                    emit("error", "日期格式错误")
                    return

                if date_str == today:
                    emit("log", "正在获取行业板块数据（东方财富）...")
                    industry_sectors = fetch_industry_top_bottom()
                    inflow_count = sum(1 for s in industry_sectors if s.get("rank_group") == "inflow")
                    outflow_count = len(industry_sectors) - inflow_count
                    emit("log", f"行业板块获取完成：净流入 {inflow_count} + 净流出 {outflow_count} = {len(industry_sectors)} 个")

                    emit("log", "正在获取概念板块数据（东方财富）...")
                    concept_sectors = fetch_concept_top_bottom()
                    inflow_count_c = sum(1 for s in concept_sectors if s.get("rank_group") == "inflow")
                    outflow_count_c = len(concept_sectors) - inflow_count_c
                    emit("log", f"概念板块获取完成：净流入 {inflow_count_c} + 净流出 {outflow_count_c} = {len(concept_sectors)} 个")

                    if not industry_sectors and not concept_sectors:
                        emit("error", "未获取到任何板块数据，今日可能非交易日（周末/节假日），请确认日期后重试")
                        return
                else:
                    emit("log", f"正在获取 {date_str} 历史行业数据...")
                    industry_sectors = fetch_historical_sectors(date_str, "industry")
                    emit("log", f"历史行业: {len(industry_sectors)} 个")

                    emit("log", f"正在获取 {date_str} 历史概念数据...")
                    concept_sectors = fetch_historical_sectors(date_str, "concept")
                    emit("log", f"历史概念: {len(concept_sectors)} 个")

                    if not industry_sectors and not concept_sectors:
                        emit("error", f"{date_str} 无有效交易数据，该日期可能非交易日")
                        return

                emit("log", "保存行业数据到本地缓存...")
                save_daily_data(industry_sectors, date_str, "industry")
                emit("log", "保存概念数据到本地缓存...")
                save_daily_data(concept_sectors, date_str, "concept")
                emit("log", "数据已保存")
                emit("data", json.dumps({
                    "industry": industry_sectors,
                    "concept": concept_sectors,
                    "source": "eastmoney"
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
                    while not log_queue.empty():
                        msg = log_queue.get_nowait()
                        if msg["type"] != "__done__":
                            yield json.dumps(msg, ensure_ascii=False) + "\n"
                    break
                continue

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
            if not os.path.isfile(cache_path) or os.path.getsize(cache_path) == 0:
                type_label = "行业" if sector_type == "industry" else "概念"
                yield emit("log", f"❌ {date_str} 无{type_label}数据，请先拉取")
                yield emit("error", f"{date_str} 无{type_label}数据，请先拉取")
                return
            try:
                sectors = pd.read_csv(cache_path).to_dict('records')
            except Exception:
                sectors = []
            type_label = "行业" if sector_type == "industry" else "概念"
            yield emit("log", f"✅ 已加载 {len(sectors)} 个{type_label}板块")
            yield emit("progress", f"已加载 {len(sectors)} 个{type_label}板块")

            # Load both types for event analysis
            industry_sectors = read_sectors_by_type(date_str, "industry")
            concept_sectors = read_sectors_by_type(date_str, "concept")

            if industry_sectors or concept_sectors:
                events, timeline, ticker = analyze_all_content(
                    industry_sectors, concept_sectors, date_str)
                if events:
                    yield emit("log", f"✅ 大模型生成 {len(events)} 个市场事件")
                else:
                    yield emit("log", f"⚠️ 大模型分析失败，使用默认事件")
                    events = get_fallback_events(TOTAL_FRAMES)
            else:
                events = get_fallback_events(TOTAL_FRAMES)
                yield emit("log", f"⚠️ 无行业+概念数据，使用默认事件")

            fmt_label = "App (9:16)" if fmt == "mobile" else "TV (16:9)"
            yield emit("log", f"🎬 开始渲染: {fmt_label}")

            yield emit("log", f"▶️ 开始生成 {date_str} {type_label}全天视频 ({fmt_label})...")
            yield emit("progress", "生成视频...")
            generate_video(sectors, date_str, sector_type=sector_type, events=events, format=fmt)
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
    return {
        "has_api_key": bool(AI_API_KEY),
        "api_base": AI_BASE_URL,
        "model": AI_MODEL,
        "sessions": {k: v['title_suffix'] for k, v in SESSION_CONFIGS.items()},
    }


@app.post("/api/config")
def api_config_save(body: dict = Body(...)):
    env_path = os.path.join(PROJECT_ROOT, '.env')
    with open(env_path, 'w') as f:
        f.write(f"OPENAI_API_KEY={body.get('api_key', '')}\n")
        f.write(f"OPENAI_BASE_URL={body.get('api_base', AI_BASE_URL)}\n")
        f.write(f"AI_MODEL={body.get('model', AI_MODEL)}\n")
    reload_ai_config()
    return {"ok": True}


@app.post("/api/optimize-copy")
async def api_optimize_copy(body: dict = Body(...)):
    """Re-generate AI copywriting for a given date+session, save & return."""
    date_str = body.get("date")
    session = body.get("session")
    if not date_str or not session:
        return JSONResponse({"error": "缺少参数 date 或 session"}, status_code=400)
    sectors = read_sectors(date_str)
    if not sectors:
        return JSONResponse({"error": f"{date_str} 无板块数据"}, status_code=400)
    try:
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
