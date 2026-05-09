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
from config import PROJECT_ROOT, target_sectors, SESSION_CONFIGS, AI_API_KEY, AI_BASE_URL, AI_MODEL
from data_fetcher import match_sectors, fetch_akshare_data, fetch_historical_data, save_daily_data
from video_generator import generate_video
from copy_generator import generate_copywriting, generate_copywriting_ai
from scheduler import scheduler

app = FastAPI(title="A股资金流向视频生成器")
templates = Jinja2Templates(directory=os.path.join(os.path.dirname(__file__), "templates"))

OUTPUT_DIR = os.path.join(PROJECT_ROOT, 'output')
DATA_DIR = os.path.join(PROJECT_ROOT, 'data')
VIDEO_CONFIG_PATH = os.path.join(PROJECT_ROOT, 'web_config.json')

# 默认视频参数（与 config.py 同步）
DEFAULT_VIDEO_CONFIG = {
    "fps": 30,
    "duration": 10,
    "dpi": 100,
    "width": 1080,
    "height": 1920,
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
    sectors = read_sectors(date_str)
    v = get_videos(date_str)
    c = get_copy(date_str)
    return {"sectors": sectors or [], "videos": v, "copy": c}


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
                    emit("log", "正在通过 AKShare 获取实时数据...")
                    cf, indf = fetch_akshare_data()
                    if cf is not None:
                        emit("log", f"概念板块数据获取完成，共 {len(cf)} 条")
                    else:
                        emit("log", "概念板块数据为空")
                    if indf is not None:
                        emit("log", f"行业板块数据获取完成，共 {len(indf)} 条")
                    else:
                        emit("log", "行业板块数据为空")

                    if (cf is None or cf.empty) and (indf is None or indf.empty):
                        emit("error", "未获取到任何板块数据，今日可能非交易日（周末/节假日），请确认日期后重试")
                        return

                    emit("log", f"正在匹配 {len(target_sectors)} 个目标板块...")
                    sectors = match_sectors(target_sectors, concept_df=cf, industry_df=indf)
                    source = "realtime"
                else:
                    emit("log", f"正在获取 {date_str} 历史数据...")
                    sectors = fetch_historical_data(date_str)
                    if len(sectors) < 5:
                        emit("error", f"{date_str} 无有效交易数据（仅匹配到 {len(sectors)} 个板块），该日期可能非交易日")
                        return
                    source = "historical"

                estimated = sum(1 for s in sectors if s.get('source') == 'estimated')
                real = len(sectors) - estimated
                emit("log", f"匹配完成：{real} 个真实数据 + {estimated} 个估算（非交易日或数据缺失）")
                if estimated > len(sectors) * 0.5:
                    emit("log", "⚠️ 超过半数板块为估算值，该日期可能非交易日，数据仅供参考")

                emit("log", "保存数据到本地缓存...")
                save_daily_data(sectors, date_str)
                emit("log", "数据已保存")
                emit("data", json.dumps({
                    "sectors": sectors, "source": source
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

    async def stream():
        def emit(tp, text):
            return json.dumps({"type": tp, "text": text}, ensure_ascii=False) + "\n"

        try:
            cache_path = os.path.join(DATA_DIR, date_str, 'sectors.csv')
            if not os.path.isfile(cache_path):
                yield emit("log", f"❌ {date_str} 无数据，请先拉取")
                yield emit("error", f"{date_str} 无数据，请先拉取")
                return
            sectors = pd.read_csv(cache_path).to_dict('records')
            yield emit("log", f"✅ 已加载 {len(sectors)} 个板块")
            yield emit("progress", f"已加载 {len(sectors)} 个板块")

            vcfg = dict(DEFAULT_VIDEO_CONFIG)
            incoming = body.get("video_config")
            if incoming and isinstance(incoming, dict):
                for k in DEFAULT_VIDEO_CONFIG:
                    v = incoming.get(k)
                    if v is not None and isinstance(v, (int, float)):
                        vcfg[k] = int(v)
            else:
                vcfg = load_video_config()
            yield emit("log", f"🎬 视频参数: {vcfg['fps']}fps · {vcfg['duration']}秒 · {vcfg['width']}×{vcfg['height']} · DPI={vcfg['dpi']}")

            yield emit("log", f"▶️ 开始生成 {date_str} 全天视频...")
            yield emit("progress", "生成视频...")
            generate_video(sectors, date_str, fps=vcfg['fps'], duration=vcfg['duration'],
                           dpi=vcfg['dpi'], width=vcfg['width'], height=vcfg['height'])
            yield emit("log", f"✅ 全天视频生成完成")

            fn = generate_copywriting_ai if use_ai else generate_copywriting
            yield emit("log", f"✍️ 生成文案（{'AI' if use_ai else '模板'}模式）...")
            text = fn(sectors, date_str, 'full')
            sfx = "_ai" if use_ai else ""
            with open(os.path.join(DATA_DIR, date_str, f'copy{sfx}_全天.txt'), 'w', encoding='utf-8') as f:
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
        "sectors": target_sectors,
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
    uvicorn.run(app, host="0.0.0.0", port=8084)


if __name__ == '__main__':
    main()
