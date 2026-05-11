import React from 'react';
import { interpolate } from 'remotion';

interface BackgroundProps {
  frame: number;
  totalFrames: number;
}

const containerStyle: React.CSSProperties = {
  position: 'absolute',
  top: 0,
  left: 0,
  width: 1080,
  height: 1920,
  background: 'linear-gradient(180deg, #081018 0%, #0B1220 30%, #101826 60%, #0A0F18 100%)',
  overflow: 'hidden',
};

const GridOverlay: React.FC = () => {
  const lines: React.ReactNode[] = [];

  for (let y = 0; y <= 1920; y += 80) {
    lines.push(
      <line
        key={`h${y}`}
        x1={0}
        y1={y}
        x2={1080}
        y2={y}
        stroke="#2a3550"
        strokeWidth={0.5}
        opacity={y === 0 || y >= 1920 - 1 ? 0.15 : 0.06}
      />,
    );
  }

  for (let x = 0; x <= 1080; x += 80) {
    lines.push(
      <line
        key={`v${x}`}
        x1={x}
        y1={0}
        x2={x}
        y2={1920}
        stroke="#2a3550"
        strokeWidth={0.5}
        opacity={x === 0 || x >= 1080 - 1 ? 0.15 : 0.06}
      />,
    );
  }

  return (
    <svg width={1080} height={1920} style={{ position: 'absolute', top: 0, left: 0, zIndex: 1 }}>
      {lines}
    </svg>
  );
};

const RadarScan: React.FC<BackgroundProps> = ({ frame, totalFrames }) => {
  const cycleFrames = totalFrames * 2;
  const progress = (frame % cycleFrames) / cycleFrames;
  const sweepAngle = interpolate(progress, [0, 1], [5, 90], { extrapolateRight: 'clamp' });

  const cx = 540;
  const cy = 1920;
  const radius = 2200;
  const startAngleDeg = -180;
  const endAngleDeg = startAngleDeg + sweepAngle;
  const rad = (deg: number) => (deg * Math.PI) / 180;

  const x1 = cx + radius * Math.cos(rad(startAngleDeg));
  const y1 = cy + radius * Math.sin(rad(startAngleDeg));
  const xe = cx + radius * Math.cos(rad(endAngleDeg));
  const ye = cy + radius * Math.sin(rad(endAngleDeg));
  const largeArc = sweepAngle > 180 ? 1 : 0;

  return (
    <svg width={1080} height={1920} style={{ position: 'absolute', top: 0, left: 0, zIndex: 1 }}>
      <defs>
        <linearGradient id="radarGrad" x1="0" y1="1" x2="0" y2="0">
          <stop offset="0%" stopColor="#4a80d0" stopOpacity={0.08} />
          <stop offset="100%" stopColor="#4a80d0" stopOpacity={0} />
        </linearGradient>
      </defs>
      <path
        d={`M ${x1} ${y1} A ${radius} ${radius} 0 ${largeArc} 1 ${xe} ${ye} L ${cx} ${cy} Z`}
        fill="url(#radarGrad)"
        opacity={0.5}
      />
      <path
        d={`M ${x1} ${y1} A ${radius} ${radius} 0 ${largeArc} 1 ${xe} ${ye}`}
        fill="none"
        stroke="#4a80d0"
        strokeWidth={1.5}
        opacity={0.25}
      />
      <line x1={cx} y1={cy} x2={xe} y2={ye} stroke="#4a80d0" strokeWidth={1} opacity={0.15} />
    </svg>
  );
};

const Vignette: React.FC = () => (
  <div
    style={{
      position: 'absolute',
      top: 0,
      left: 0,
      width: 1080,
      height: 1920,
      background:
        'radial-gradient(ellipse 60% 70% at 50% 40%, rgba(20,60,120,0.06) 0%, transparent 70%)',
      zIndex: 2,
      pointerEvents: 'none',
    }}
  />
);

export const Background: React.FC<BackgroundProps> = ({ frame, totalFrames }) => (
  <div style={containerStyle}>
    <GridOverlay />
    <RadarScan frame={frame} totalFrames={totalFrames} />
    <Vignette />
  </div>
);
