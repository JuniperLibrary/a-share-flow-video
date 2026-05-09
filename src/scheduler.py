import os
import json
import threading
import time
import logging
from datetime import datetime, date, timedelta
import pandas as pd

from config import PROJECT_ROOT, target_sectors, SESSION_CONFIGS, AI_API_KEY
from data_fetcher import fetch_akshare_data, match_sectors, save_daily_data
from video_generator import generate_video
from copy_generator import generate_copywriting, generate_copywriting_ai

logger = logging.getLogger(__name__)


class DailyScheduler:
    """Background scheduler that runs the full pipeline daily after market close."""

    def __init__(self):
        self._enabled = False
        self._run_time = "15:05"
        self._thread = None
        self._stop = threading.Event()
        self.last_run = None
        self.last_status = None
        self._is_running = False

    @staticmethod
    def _load_video_config():
        config_path = os.path.join(PROJECT_ROOT, 'web_config.json')
        defaults = {"fps": 30, "duration": 10, "dpi": 100, "width": 1080, "height": 1920}
        if os.path.isfile(config_path):
            try:
                with open(config_path, 'r') as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    for k in defaults:
                        v = data.get(k)
                        if v is not None and isinstance(v, (int, float)):
                            defaults[k] = int(v)
            except Exception:
                pass
        return defaults

    @property
    def enabled(self):
        return self._enabled

    @enabled.setter
    def enabled(self, value):
        self._enabled = value
        if value and not (self._thread and self._thread.is_alive()):
            self.start()
        elif not value and self._thread:
            self.stop()

    @property
    def run_time(self):
        return self._run_time

    @run_time.setter
    def run_time(self, value):
        self._run_time = value

    def start(self):
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=5)
            self._thread = None

    def _loop(self):
        while not self._stop.is_set():
            now = datetime.now()
            if self._should_run(now):
                self._execute()
            self._stop.wait(60)

    def _should_run(self, now):
        if not self._enabled or self._is_running:
            return False
        if now.weekday() >= 5:
            return False
        if self.last_run and self.last_run.date() == now.date():
            return False
        try:
            h, m = map(int, self._run_time.split(':'))
            target = now.replace(hour=h, minute=m, second=0, microsecond=0)
            return now >= target
        except (ValueError, TypeError):
            return False

    def _execute(self):
        self._is_running = True
        self.last_status = None
        today_str = date.today().strftime('%Y-%m-%d')
        logger.info("Scheduler: starting pipeline for %s", today_str)
        data_dir = os.path.join(PROJECT_ROOT, 'data', today_str)
        try:
            cf, indf = fetch_akshare_data()
            if cf is None and indf is None:
                raise RuntimeError("无法获取板块数据")
            sectors = match_sectors(target_sectors, concept_df=cf, industry_df=indf)
            if len(sectors) < 5:
                raise RuntimeError(f"匹配板块不足 ({len(sectors)})")
            save_daily_data(sectors, today_str)
            logger.info("Scheduler: %d sectors fetched", len(sectors))

            # 读取视频配置（帧率/时长等）
            vcfg = self._load_video_config()

            # 生成全天视频 + 文案
            generate_video(sectors, today_str, fps=vcfg['fps'], duration=vcfg['duration'],
                           dpi=vcfg['dpi'], width=vcfg['width'], height=vcfg['height'])
            label = '全天'
            tpl = generate_copywriting(sectors, today_str, 'full')
            with open(os.path.join(data_dir, f'copy_{label}.txt'), 'w', encoding='utf-8') as f:
                f.write(tpl)
            if AI_API_KEY:
                try:
                    ai_text = generate_copywriting_ai(sectors, today_str, 'full')
                    with open(os.path.join(data_dir, f'copy_ai_{label}.txt'), 'w', encoding='utf-8') as f:
                        f.write(ai_text)
                except Exception as e:
                    logger.warning("Scheduler: AI copy failed: %s", e)
            logger.info("Scheduler: pipeline complete for %s", today_str)

            self.last_status = "success"
            logger.info("Scheduler: pipeline complete for %s", today_str)
        except Exception as e:
            self.last_status = f"error: {e}"
            logger.error("Scheduler: pipeline failed: %s", e)
        finally:
            self.last_run = datetime.now()
            self._is_running = False

    def run_now(self):
        t = threading.Thread(target=self._execute, daemon=True)
        t.start()
        return t

    def get_status(self):
        next_run = None
        if self._enabled:
            try:
                h, m = map(int, self._run_time.split(':'))
                now = datetime.now()
                target = now.replace(hour=h, minute=m, second=0, microsecond=0)
                if target <= now or (self.last_run and self.last_run.date() == now.date()):
                    target += timedelta(days=1)
                next_run = target.isoformat()
            except (ValueError, TypeError):
                pass
        return {
            "enabled": self._enabled,
            "run_time": self._run_time,
            "last_run": self.last_run.isoformat() if self.last_run else None,
            "last_status": self.last_status,
            "next_run": next_run,
            "is_running": self._is_running,
        }


scheduler = DailyScheduler()
