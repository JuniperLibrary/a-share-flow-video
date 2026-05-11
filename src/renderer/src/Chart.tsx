import React, { useMemo } from 'react';
import type { SectorData } from './types';

interface ChartProps {
  sectors: SectorData[];
  frame: number;
  totalFrames: number;
}

const X_MIN = 0;
const X_MAX = 330; // 全天交易分钟数：9:30→15:00
const NUM_POINTS = 300;

const CHART = {
  left: 50,
  right: 620,
  top: 210,
  bottom: 1700,
  labelRight: 638,
};

const XTICKS = [
  { pos: 0, label: '9:30' },
  { pos: 60, label: '10:30' },
  { pos: 120, label: '11:30' },
  { pos: 180, label: '13:00' },
  { pos: 240, label: '14:00' },
  { pos: 300, label: '15:00' },
];

const chartW = CHART.right - CHART.left;
const chartH = CHART.bottom - CHART.top;

/* ── 种子随机数生成器（确定性） ── */
function createRNG(seed: number) {
  let s = seed | 0;
  return () => {
    s = (s * 1664525 + 1013904223) | 0;
    return (s >>> 0) / 4294967296;
  };
}

/* ── 生成单条模拟曲线 ── */
function generateCurve(net: number, numPts: number, seed: number): Float64Array {
  const rng = createRNG(seed);
  const base = new Float64Array(numPts);
  const noise = new Float64Array(numPts);

  for (let i = 0; i < numPts; i++) {
    const t = i / (numPts - 1);
    if (net > 0) {
      base[i] = net * Math.pow(Math.sin((t * Math.PI) / 2), 1.5);
    } else {
      base[i] = net * (1 - Math.cos(t * Math.PI)) / 2;
    }
    noise[i] = (rng() - 0.5) * Math.abs(net) * 0.04;
  }

  const data = new Float64Array(numPts);
  let cumNoise = 0;
  for (let i = 0; i < numPts; i++) {
    cumNoise += noise[i];
    data[i] = base[i] + cumNoise * 0.05;
  }
  return data;
}

/* ── 曲线数据 → SVG path ── */
function pointsToPath(
  xVals: Float64Array | number[],
  yVals: Float64Array | number[],
  xScale: (v: number) => number,
  yScale: (v: number) => number,
): string {
  const n = xVals.length;
  if (n < 2) return '';

  let d = `M ${xScale(xVals[0])} ${yScale(yVals[0])}`;

  for (let i = 0; i < n - 1; i++) {
    const x1 = xScale(xVals[i]);
    const y1 = yScale(yVals[i]);
    const x2 = xScale(xVals[i + 1]);
    const y2 = yScale(yVals[i + 1]);

    // 二次贝塞尔：中点控制
    const cx = (x1 + x2) / 2;
    const cy = (y1 + y2) / 2;
    d += ` Q ${x1} ${y1} ${cx} ${cy}`;
  }
  return d;
}

/* ── 零轴发光分割线 ── */
const ZeroLine: React.FC<{
  yZero: number;
}> = ({ yZero }) => (
  <>
    <line
      x1={CHART.left}
      y1={yZero}
      x2={CHART.right}
      y2={yZero}
      stroke="#3a5570"
      strokeWidth={2}
      opacity={0.95}
    />
    <line
      x1={CHART.left}
      y1={yZero}
      x2={CHART.right}
      y2={yZero}
      stroke="#4a6a90"
      strokeWidth={6}
      opacity={0.15}
    />
  </>
);

export const Chart: React.FC<ChartProps> = ({ sectors, frame, totalFrames }) => {
  /* ── 计算 Y 轴范围（紧凑边距减少曲线挤压） ── */
  const yBounds = useMemo(() => {
    if (sectors.length === 0) return { min: -50, max: 100 };
    const nets = sectors.map((s) => s.net);
    const maxIn = Math.max(...nets);
    const minOut = Math.min(...nets);
    const range = maxIn - minOut;
    const padding = Math.max(range * 0.12, 15);
    return {
      max: Math.ceil((maxIn + padding) / 10) * 10,
      min: Math.floor((minOut - padding) / 10) * 10,
    };
  }, [sectors]);

  /* ── 生成所有曲线数据（确定性，依赖 sectors 顺序和数量） ── */
  const curves = useMemo(() => {
    return sectors.map((s, i) => ({
      ...s,
      data: generateCurve(s.net, NUM_POINTS, i * 9999 + 42),
    }));
  }, [sectors]);

  /* ── 所有板块都显示标签，按绝对值排序后用于错位分配 ── */
  const sectorRank = useMemo(() => {
    if (sectors.length === 0) return new Map<string, number>();
    const sorted = [...sectors].sort((a, b) => Math.abs(b.net) - Math.abs(a.net));
    const map = new Map<string, number>();
    sorted.forEach((s, i) => map.set(s.name, i));
    return map;
  }, [sectors]);

  /* ── Y 轴刻度和映射函数（根据数据范围自适应步长） ── */
  const dataRange = yBounds.max - yBounds.min;
  let yTickStep: number;
  if (dataRange <= 100) yTickStep = 10;
  else if (dataRange <= 300) yTickStep = 20;
  else if (dataRange <= 600) yTickStep = 30;
  else yTickStep = 50;
  const yTicks: number[] = [];
  for (let v = yBounds.min; v <= yBounds.max; v += yTickStep) {
    yTicks.push(v);
  }

  const xScale = (v: number) => CHART.left + (v / X_MAX) * chartW;
  const yScale = (v: number) =>
    CHART.bottom - ((v - yBounds.min) / (yBounds.max - yBounds.min)) * chartH;

  /* ── 标签碰撞检测：根据数据密度自适应最小间距 ── */
  const visibleLabels = useMemo(() => {
    if (sectors.length === 0) return new Set<string>();
    const sorted = [...sectors]
      .map(s => ({ name: s.name, y: yScale(s.net) }))
      .sort((a, b) => a.y - b.y);
    // 计算平均 Y 间距，自适应最小间隙
    let totalGap = 0;
    for (let i = 1; i < sorted.length; i++) {
      totalGap += Math.abs(sorted[i].y - sorted[i - 1].y);
    }
    const avgGap = totalGap / Math.max(1, sorted.length - 1);
    // 最小 28px（密集数据），最大 40px（稀疏数据），跟随平均间距
    const MIN_LABEL_GAP = Math.min(40, Math.max(28, avgGap * 0.55));

    const keep = new Set<string>();
    let lastY: number | null = null;
    for (const s of sorted) {
      if (lastY === null || Math.abs(s.y - lastY) >= MIN_LABEL_GAP) {
        keep.add(s.name);
        lastY = s.y;
      }
    }
    return keep;
  }, [sectors, yBounds]);

  const yZero = yScale(0);
  const progress = frame / totalFrames;
  const currentIdx = Math.round(progress * (NUM_POINTS - 1));

  /* ── X 轴刻度值 ── */
  const xTickVals = XTICKS.map((t) => xScale(t.pos));

  /* ── 主线条识别（主力资金净流入绝对值最大） ── */
  const mainLineId = useMemo(() => {
    if (sectors.length === 0) return null;
    let maxAbs = 0;
    let main = sectors[0].name;
    for (const s of sectors) {
      if (Math.abs(s.net) > maxAbs) {
        maxAbs = Math.abs(s.net);
        main = s.name;
      }
    }
    return main;
  }, [sectors]);

  /* ── 曲线绘制 ── */
  const curvesJSX = curves.map((sector) => {
    const xValues = new Float64Array(currentIdx + 1);
    const yValues = new Float64Array(currentIdx + 1);
    for (let i = 0; i <= currentIdx; i++) {
      xValues[i] = (i / (NUM_POINTS - 1)) * X_MAX;
      yValues[i] = sector.data[i];
    }

    const pathD = pointsToPath(xValues, yValues, xScale, yScale);
    const isMain = sector.name === mainLineId;
    const sectorRankIdx = sectorRank.get(sector.name) ?? 99;
    const hasLabel = visibleLabels.has(sector.name);
    const labelWeight = isMain ? 1 : hasLabel ? (sectorRankIdx < 6 ? 0.7 : 0.4) : 0.2;

    /* 端点 */
    const endX = currentIdx > 0 ? xScale(xValues[currentIdx]) : 0;
    const endY = currentIdx > 0 ? yScale(yValues[currentIdx]) : 0;

    /* 末端标签（所有板块都显示，错位避免重叠） */
    const label = `${sector.name} ${sector.net >= 0 ? '+' : ''}${sector.net.toFixed(1)}`;
    const xRight = CHART.right;
    const staggerOffset = [0, 24, -20, 20, -24, 0, 22, -18, 18, -22, 0, 24, -20, 20, -24, 0, 22, -18, 18, -22];
    const isNearRight = endX + 15 > xRight;
    const rawStagger = staggerOffset[sectorRankIdx % staggerOffset.length] * 0.6;
    // 右侧标签只允许正错位（向右），防止名称跑到曲线左侧
    const staggerX = isNearRight ? Math.max(0, rawStagger) : rawStagger;
    const labelX = (isNearRight ? CHART.labelRight + 2 : endX + 15) + staggerX;
    const labelAlign = isNearRight ? 'end' : 'start';

    return (
      <g key={sector.name}>
        {/* 外发光 */}
        <path
          d={pathD}
          fill="none"
          stroke={sector.color}
          strokeWidth={isMain ? 18 : labelWeight > 0.5 ? 8 : 3}
          opacity={isMain ? 0.08 : labelWeight > 0.5 ? 0.05 : 0.02}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        {/* 内发光 */}
        <path
          d={pathD}
          fill="none"
          stroke={sector.color}
          strokeWidth={isMain ? 8 : labelWeight > 0.5 ? 4 : 1.5}
          opacity={isMain ? 0.25 : labelWeight > 0.5 ? 0.12 : 0.05}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        {/* 主线 */}
        <path
          d={pathD}
          fill="none"
          stroke={sector.color}
          strokeWidth={(labelWeight > 0.5 ? 0.7 : 0.3) * 4 + (isMain ? 1 : 0.5)}
          opacity={isMain ? 1 : labelWeight > 0.5 ? 0.6 : 0.2}
          strokeLinecap="round"
          strokeLinejoin="round"
        />

        {/* 端点 */}
        {currentIdx > 2 && (
          <circle
            cx={endX}
            cy={endY}
            r={isMain ? 8 : labelWeight > 0.5 ? 5 : 2}
            fill={sector.color}
            stroke="#ffffff"
            strokeWidth={isMain ? 2 : labelWeight > 0.5 ? 1 : 0.3}
            opacity={Math.min((currentIdx - 2) / 8, 1) * (isMain ? 1 : labelWeight > 0.5 ? 0.8 : 0.15)}
          />
        )}

        {/* 标签（通过碰撞检测的板块才显示，按 rank 控制大小/亮度） */}
        {currentIdx > 2 && hasLabel && (
          <text
            x={labelX}
            y={endY + 6}
            fill={sector.color}
            fontSize={isMain ? 30 : labelWeight > 0.5 ? 22 : 18}
            fontWeight={isMain ? 700 : labelWeight > 0.5 ? 600 : 400}
            textAnchor={labelAlign}
            dominantBaseline="middle"
            opacity={Math.min((currentIdx - 2) / 10, 1) * (isMain ? 1 : labelWeight > 0.5 ? 0.7 : 0.4)}
            style={{
              textShadow: `0 0 12px ${sector.color}66, 0 0 24px ${sector.color}33`,
              fontFamily: '"PingFang SC", "Helvetica Neue", sans-serif',
            }}
          >
            {label}
          </text>
        )}
      </g>
    );
  });

  /* ── SVG 图表 ── */
  return (
    <svg
      width={1080}
      height={1920}
      style={{ position: 'absolute', top: 0, left: 0, zIndex: 5, pointerEvents: 'none' }}
    >
      {/* 网格（X轴） */}
      {xTickVals.map((x, i) => (
        <line
          key={`xgrid${i}`}
          x1={x}
          y1={CHART.top}
          x2={x}
          y2={CHART.bottom}
          stroke="#2a3550"
          strokeWidth={0.5}
          opacity={0.35}
        />
      ))}

      {/* 网格（Y轴） */}
      {yTicks.map((v) => (
        <line
          key={`ygrid${v}`}
          x1={CHART.left}
          y1={yScale(v)}
          x2={CHART.right}
          y2={yScale(v)}
          stroke="#2a3550"
          strokeWidth={0.8}
          opacity={0.5}
        />
      ))}

      {/* 零轴 */}
      {yScale(0) >= CHART.top && yScale(0) <= CHART.bottom && (
        <ZeroLine yZero={yZero} />
      )}

      {/* X轴标签 */}
      {XTICKS.map((t, i) => (
        <text
          key={`xlabel${i}`}
          x={xTickVals[i]}
          y={CHART.bottom + 36}
          fill="#667788"
          fontSize={22}
          textAnchor="middle"
          fontFamily='"Helvetica Neue", Arial, sans-serif'
        >
          {t.label}
        </text>
      ))}

      {/* Y轴标签 */}
      {yTicks.map((v) => {
        const y = yScale(v);
        if (y < CHART.top || y > CHART.bottom) return null;
        return (
          <text
            key={`ylabel${v}`}
            x={CHART.left - 18}
            y={y + 7}
            fill="#667788"
            fontSize={20}
            textAnchor="end"
            fontFamily='"Helvetica Neue", Arial, sans-serif'
          >
            {v >= 0 ? `+${v}` : `${v}`}
          </text>
        );
      })}

      {/* 单位标签 */}
      <text
        x={CHART.left}
        y={CHART.top - 14}
        fill="#556677"
        fontSize={18}
        textAnchor="start"
        fontFamily='"Helvetica Neue", Arial, sans-serif'
      >
        主力资金净流入（亿）
      </text>

      {/* 曲线 */}
      {curvesJSX}
    </svg>
  );
};
