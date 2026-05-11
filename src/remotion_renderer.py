import json
import os
import subprocess
import sys
from pathlib import Path

RENDERER_DIR = Path(__file__).parent / "renderer"
FPS = 60
TOTAL_FRAMES = 900  # 固定总帧数，曲线 1x 线性速度


def render_video(
    sectors_info: list[dict],
    date_str: str,
    output_path: str,
    fps: int = FPS,
    sector_type: str = "industry",
) -> str:
    """Render Bloomberg-style video using Remotion.

    Args:
        sectors_info: list of dicts with keys 'name', 'net'
        date_str: date string in 'YYYY-MM-DD' format
        output_path: absolute path for output mp4
        fps: frames per second (default 60). Only affects smoothness,
             curve animation speed is controlled by TOTAL_FRAMES.
        sector_type: "industry" or "concept"

    Returns:
        output_path on success

    Raises:
        RuntimeError if render fails
    """
    from datetime import datetime
    dt = datetime.strptime(date_str, "%Y-%m-%d")
    display_date = dt.strftime("%m-%d")

    type_label = "行业" if sector_type == "industry" else "概念"

    props = json.dumps({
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
    })

    entry = str(RENDERER_DIR / "src" / "index.ts")
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    cmd = [
        "npx", "remotion", "render",
        entry,
        "BloombergVideo",
        output_path,
        "--props", props,
        "--overwrite",
        "--fps", str(fps),
        "--frames", f"0-{TOTAL_FRAMES - 1}",
    ]

    print(f"[remotion] rendering {len(sectors_info)} sectors → {output_path}")
    print(f"[remotion] {TOTAL_FRAMES} frames @ {fps}fps = {TOTAL_FRAMES / fps:.1f}s")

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
    # Quick test with fake data
    test_sectors = [
        {"name": "机器人", "net": 42.5, "color": "#00F0FF"},
        {"name": "AI应用", "net": 28.3, "color": "#FFB347"},
        {"name": "半导体", "net": 16.2, "color": "#7AA2FF"},
        {"name": "CPO", "net": 12.1, "color": "#00FFA8"},
        {"name": "军工", "net": -8.5, "color": "#FF6B8A"},
        {"name": "白酒", "net": -18.2, "color": "#FFD700"},
    ]
    out = "E:/dingchuan/a-share-flow-video/output/test_concept.mp4"
    render_video(test_sectors, "2026-05-11", out, sector_type="concept")
    print(f"Test video: {out}")
