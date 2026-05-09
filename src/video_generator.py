import numpy as np
import matplotlib
matplotlib.use('Agg')

import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import os
from datetime import datetime
from config import PROJECT_ROOT, color_map, WIDTH, HEIGHT, DPI, FPS, DURATION

plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'Heiti TC', 'SimHei']
plt.rcParams['axes.unicode_minus'] = False

# 全天版固定配置（不再区分早盘/午盘）
FULL_CONFIG = {
    'xlim': (0, 360),
    'xticks': [0, 60, 120, 180, 240, 300, 330],
    'xticklabels': ['9:30', '10:30', '11:30', '13:00', '14:00', '14:30', '15:00'],
    'total_span': 330,
}


def generate_data(net, minutes, total_span=330):
    t = minutes / total_span
    if net > 0:
        base = net * np.sin(t * np.pi/2) ** 1.5
        noise = np.random.normal(0, net * 0.02, len(minutes))
        return base + noise.cumsum() * 0.05
    else:
        base = net * (1 - np.cos(t * np.pi)) / 2
        noise = np.random.normal(0, abs(net) * 0.02, len(minutes))
        return base + noise.cumsum() * 0.08


def generate_video(sectors_info, date_str, fps=None, duration=None, dpi=None, width=None, height=None):
    _fps = fps or FPS
    _dur = duration or DURATION
    _dpi = dpi or DPI
    _w = width or WIDTH
    _h = height or HEIGHT

    total_span = FULL_CONFIG['total_span']
    session_minutes = np.linspace(0, total_span, 300)

    np.random.seed(42)
    sectors = []
    for info in sectors_info:
        name = info['name']
        net = info['net']
        color = color_map.get(name, '#888888')
        sectors.append({'name': name, 'color': color, 'net': net})

    curve_data = {s['name']: generate_data(s['net'], session_minutes, total_span) for s in sectors}
    print(f"生成视频 ({len(sectors)} 个板块, 全天)")

    # ── Figure —— 深蓝渐变背景 ──
    fig = plt.figure(figsize=(_w / _dpi, _h / _dpi), dpi=_dpi, facecolor='#0a0e1a')
    # 修复：grad_img 尺寸为 (_h, _w, 3) = (1920, 1080, 3)，正好填充画布
    grad = np.linspace(0, 1, _h).reshape(-1, 1)
    grad_2d = np.broadcast_to(grad, (_h, _w))
    top_rgb = np.array([8, 14, 28]) / 255
    bot_rgb = np.array([14, 26, 48]) / 255
    grad_img = np.stack([
        top_rgb[0] * (1 - grad_2d) + bot_rgb[0] * grad_2d,
        top_rgb[1] * (1 - grad_2d) + bot_rgb[1] * grad_2d,
        top_rgb[2] * (1 - grad_2d) + bot_rgb[2] * grad_2d,
    ], axis=-1)
    fig.figimage(grad_img, zorder=-1, origin='upper')

    # ── 图表区 —— 玻璃面板 ──
    ax = fig.add_axes((0.06, 0.08, 0.88, 0.72), facecolor='#0d1428')
    ax.patch.set_alpha(0.6)
    for spine in ax.spines.values():
        spine.set_visible(False)

    ax.set_xlim(*FULL_CONFIG['xlim'])
    all_nets = [s['net'] for s in sectors]
    max_in = max(all_nets) if all_nets else 100
    min_out = min(all_nets) if all_nets else -100
    ylimit_top = int(max_in + max(max_in * 0.3, 50))
    ylimit_bottom = int(min_out - max(abs(min_out) * 0.3, 50))
    ax.set_ylim(ylimit_bottom, ylimit_top)

    # ── Bloomberg 风格网格 ──
    ax.grid(axis='y', color='#2a3550', linewidth=0.8, alpha=0.6)
    ax.grid(axis='x', color='#2a3550', linewidth=0.5, alpha=0.35)
    ax.set_axisbelow(True)

    # ── 零轴 —— 发光分割 ──
    ax.axhline(y=0, color='#3a5570', linewidth=2, alpha=0.95, zorder=1)

    # ── 刻度 ──
    ax.set_xticks(FULL_CONFIG['xticks'])
    ax.set_xticklabels(FULL_CONFIG['xticklabels'], color='#8899aa', fontsize=24, fontweight='normal')
    ax.tick_params(axis='x', length=0, pad=12, colors='#8899aa')

    ytick_step = 40 if ylimit_top <= 200 else 80
    ytick_values = [v for v in range(ylimit_bottom, ylimit_top + 1, ytick_step) if v != 0]
    ax.set_yticks(ytick_values)
    ax.set_yticklabels([f'{v}亿' for v in ytick_values], color='#8899aa', fontsize=20, fontweight='normal')
    ax.tick_params(axis='y', length=0, colors='#8899aa')

    # ── 标题 —— 玻璃面板 ──
    date_display = datetime.strptime(date_str, '%Y-%m-%d').strftime('%m-%d %A')
    fig.text(0.5, 0.955, f'{date_display}  主力资金净流向',
             ha='center', va='center', color='#d0d8e8', fontsize=38, fontweight='bold',
             bbox=dict(boxstyle='round,pad=0.4', facecolor='#0d1428', edgecolor='#2a3a55', linewidth=1, alpha=0.9))

    # ── 图元 ──
    lines = {}
    glow_outer = {}
    glow_inner = {}
    points = {}
    labels = {}

    for sector in sectors:
        name = sector['name']
        color = sector['color']

        go, = ax.plot([], [], color=color, linewidth=12, alpha=0.05, zorder=1)
        glow_outer[name] = go
        gi, = ax.plot([], [], color=color, linewidth=6, alpha=0.15, zorder=2)
        glow_inner[name] = gi
        ln, = ax.plot([], [], color=color, linewidth=3.5, alpha=0.9, zorder=3)
        lines[name] = ln

        pt = ax.scatter([], [], s=280, color=color, edgecolors='white', linewidth=1.2, zorder=5, alpha=0)
        points[name] = pt

        lb = ax.text(0, 0, '', color=color, fontsize=20, fontweight='bold', alpha=0,
                     verticalalignment='center',
                     bbox=dict(boxstyle='round,pad=0.3', facecolor='#0d1428', edgecolor=color,
                               linewidth=0.8, alpha=0.7))
        labels[name] = lb

    # ── 动画 ──
    def animate(frame):
        progress = frame / (_dur * _fps)
        eased = 1 - (1 - progress) ** 3
        eased = min(eased, 1.0)
        current_idx = int(eased * (len(session_minutes) - 1))

        gap = FULL_CONFIG['xlim'][1] * 0.04

        raw_labels = []
        for sector in sectors:
            name = sector['name']
            data = curve_data[name]
            x_vals = session_minutes[:current_idx + 1]
            y_vals = data[:current_idx + 1]

            lines[name].set_data(x_vals, y_vals)
            glow_outer[name].set_data(x_vals, y_vals)
            glow_inner[name].set_data(x_vals, y_vals)

            if current_idx > 5:
                x_pos = session_minutes[current_idx]
                y_pos = data[current_idx]
                points[name].set_offsets([[x_pos, y_pos]])
                fade = min((current_idx - 5) / 10, 1.0)
                points[name].set_alpha(fade)

                labels[name].set_text(f'{name} {y_pos:.1f}')
                labels[name].set_alpha(fade)
                x_right = FULL_CONFIG['xlim'][1]
                text_w = 45  # ~12 chars * 12px / 2.64px-per-data-unit
                if x_pos + gap + text_w > x_right:
                    label_x = x_right - 3
                    labels[name].set_horizontalalignment('right')
                else:
                    label_x = x_pos + gap
                    labels[name].set_horizontalalignment('left')
                raw_labels.append((name, label_x, y_pos, y_pos))
            else:
                points[name].set_alpha(0)
                labels[name].set_alpha(0)

        if raw_labels:
            raw_labels.sort(key=lambda r: r[3], reverse=True)
            y_range = ylimit_top - ylimit_bottom
            margin = y_range * 0.04
            step = (y_range - 2 * margin) / (len(raw_labels) + 1)
            for i, (name, x_pos, y_pos, val) in enumerate(raw_labels):
                new_y = ylimit_top - margin - (i + 1) * step
                labels[name].set_position((x_pos, new_y))

        return (list(lines.values()) + list(glow_outer.values()) + list(glow_inner.values())
                + list(points.values()) + list(labels.values()))

    anim = FuncAnimation(fig, animate, frames=_dur * _fps, interval=1000 / _fps, blit=False)
    writer = matplotlib.animation.FFMpegWriter(fps=_fps, metadata=dict(artist='Sisyphus'), bitrate=4000)

    output_dir = os.path.join(PROJECT_ROOT, 'output', date_str)
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, '全天.mp4')
    anim.save(output_path, writer=writer, dpi=_dpi)
    print(f"视频已保存: {output_path}")
    plt.close()
