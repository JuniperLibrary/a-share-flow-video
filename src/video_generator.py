import os
import sys
from config import PROJECT_ROOT
from remotion_renderer import render_video as _remotion_render


def generate_video(
    sectors_info,
    date_str,
    fps=None,
    sector_type="industry",
    events=None,
    format="mobile",
):
    """Generate Bloomberg Terminal-style sentiment flow video using Remotion.

    Renders 9:16 portrait (mobile) or 16:9 landscape (TV), dark HUD background,
    smooth SVG curves, right-side ranking panel, main line auto-focus.

    Args:
        sectors_info: list of dicts with 'name', 'net'
        date_str: 'YYYY-MM-DD'
        fps: frames per second (default 60)
        sector_type: "industry" or "concept"
        events: optional list of market events from AI analysis
        format: "mobile" (9:16) or "tv" (16:9)
    """
    from remotion_renderer import FPS

    _fps = fps or FPS

    type_label = "行业" if sector_type == "industry" else "概念"
    print(f"[video] Remotion render: {len(sectors_info)} {type_label} sectors @ {_fps}fps ({format})")

    output_dir = os.path.join(PROJECT_ROOT, 'output', date_str)
    os.makedirs(output_dir, exist_ok=True)
    type_suffix = "" if sector_type == "industry" else f"_{sector_type}"
    format_suffix = "" if format == "mobile" else f"_{format}"
    output_path = os.path.join(output_dir, f'全天{type_suffix}{format_suffix}.mp4')

    try:
        _remotion_render(sectors_info, date_str, output_path, fps=_fps, sector_type=sector_type, events=events, format=format)
        print(f"视频已保存: {output_path}")
    except Exception as e:
        print(f"错误: Remotion 渲染失败: {e}", file=sys.stderr)
        raise
