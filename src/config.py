import os
from pathlib import Path

# 加载 .env 文件
env_path = Path(__file__).parent.parent / '.env'
if env_path.exists():
    with open(env_path) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, val = line.split('=', 1)
                os.environ.setdefault(key, val)

# 项目根目录（src/ 的上级）
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 视频参数
WIDTH, HEIGHT = 2160, 3840  # 4K 竖屏 9:16
FPS = 60

# 指定板块数量
TOP_COUNT = 20  # 保留此常量，暂未使用

# AI 文案生成，从环境变量读取，兼容 OpenAI 协议
#   OPENAI_API_KEY=sk-xxx
#   OPENAI_BASE_URL=https://api.openai.com/v1  (可选)
#   AI_MODEL=gpt-4o-mini                        (可选)
AI_API_KEY = os.environ.get('OPENAI_API_KEY', '')
AI_BASE_URL = os.environ.get('OPENAI_BASE_URL', 'https://api.openai.com/v1').rstrip('/')
AI_MODEL = os.environ.get('AI_MODEL', 'gpt-4o-mini')


def reload_ai_config():
    """重新从 .env 读取 AI 配置并更新全局变量 + 环境变量，实现热更新"""
    global AI_API_KEY, AI_BASE_URL, AI_MODEL
    if env_path.exists():
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, val = line.split('=', 1)
                    os.environ[key] = val
    AI_API_KEY = os.environ.get('OPENAI_API_KEY', '')
    AI_BASE_URL = os.environ.get('OPENAI_BASE_URL', 'https://api.openai.com/v1').rstrip('/')
    AI_MODEL = os.environ.get('AI_MODEL', 'gpt-4o-mini')


# 三时段配置（早盘/午盘/全天），控制 x 轴范围、刻度标签和文件命名
SESSION_CONFIGS = {
    'morning': {
        'xlim': (0, 120),
        'xticks': [0, 30, 60, 90, 120],
        'xticklabels': ['9:30', '10:00', '10:30', '11:00', '11:30'],
        'title_suffix': '早盘',
        'filename_suffix': '早盘',
        'total_span': 120,
        'bg_color': '#00ff88',
    },
    'afternoon': {
        'xlim': (0, 120),
        'xticks': [0, 30, 60, 90, 120],
        'xticklabels': ['13:00', '13:30', '14:00', '14:30', '15:00'],
        'title_suffix': '午盘',
        'filename_suffix': '午盘',
        'total_span': 120,
        'bg_color': '#ff6b6b',
    },
    'full': {
        'xlim': (0, 330),
        'xticks': [0, 60, 120, 180, 240, 300],
        'xticklabels': ['9:30', '10:30', '11:30', '13:00', '14:00', '15:00'],
        'title_suffix': '全天',
        'filename_suffix': '全天',
        'total_span': 330,
        'bg_color': None,
    },
}
