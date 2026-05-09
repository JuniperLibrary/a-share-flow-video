import os

# 项目根目录（src/ 的上级）
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 视频参数
WIDTH, HEIGHT = 1080, 1920  # 竖屏 9:16
DPI = 100
FPS = 30
DURATION = 10  # 秒

# 11个板块配色（同花顺概念+行业双源命中）
color_map = {
    '机器人': '#00ff88',
    '光纤概念': '#00ccff',
    '白酒': '#ff6b6b',
    '光伏概念': '#ffcc33',
    '稀土永磁': '#cc9900',
    'AI应用': '#ff66ff',
    'CPO': '#ff00ff',
    '商业航天': '#ff9900',
    '军工': '#ff3366',
    '电池': '#00cc66',
    '半导体': '#ff0066',
    '有色金属': '#ff8844',
    '贵金属': '#ffd700',
    '光伏设备': '#44ccff',
    '银行': '#4477ff',
    '消费电子': '#ff4488',
    '通信设备': '#44ffaa',
}

target_sectors = list(color_map.keys())

# AI 文案生成，从环境变量读取，兼容 OpenAI 协议
#   OPENAI_API_KEY=sk-xxx
#   OPENAI_BASE_URL=https://api.openai.com/v1  (可选)
#   AI_MODEL=gpt-4o-mini                        (可选)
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
