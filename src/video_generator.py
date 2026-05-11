import os
import sys
from config import PROJECT_ROOT
from remotion_renderer import render_video as _remotion_render


def generate_video(
    sectors_info,
    date_str,
    fps=None,
):
    """Generate Bloomberg Terminal-style sentiment flow video using Remotion.

    Renders 9:16 portrait, dark HUD background, smooth SVG curves,
    right-side ranking panel, main line auto-focus.

    Args:
        sectors_info: list of dicts with 'name', 'net'
        date_str: 'YYYY-MM-DD'
        fps: frames per second (default 60)
    """
    from remotion_renderer import FPS

    _fps = fps or FPS

    print(f"[video] Remotion render: {len(sectors_info)} sectors @ {_fps}fps")

    output_dir = os.path.join(PROJECT_ROOT, 'output', date_str)
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, '全天.mp4')

    try:
        _remotion_render(sectors_info, date_str, output_path, fps=_fps)
        print(f"视频已保存: {output_path}")
    except Exception as e:
        print(f"错误: Remotion 渲染失败: {e}", file=sys.stderr)
        raise
