import React from 'react';
import type { SectorData } from './types';

interface RankingPanelProps {
  sectors: SectorData[];
  frame: number;
  totalFrames: number;
}

const PANEL = {
  left: 655,
  top: 220,
  width: 280,
};

const RankingGroup: React.FC<{
  title: string;
  sectors: SectorData[];
  isPositive: boolean;
  visibleCount: number;
}> = ({ title, sectors, isPositive, visibleCount }) => {
  const color = isPositive ? '#f87171' : '#4ade80';
  const arrow = isPositive ? '↑' : '↓';

  return (
    <div style={{ marginBottom: 20 }}>
      <div
        style={{
          fontSize: 18,
          color: '#8899aa',
          fontWeight: 600,
          letterSpacing: 1,
          paddingBottom: 6,
          marginBottom: 4,
          borderBottom: `1px solid ${color}44`,
        }}
      >
        {title}
      </div>

      {sectors.map((sector, i) => {
        const isVisible = i < visibleCount;
        const opacity = isVisible ? 1 : 0;
        const transformY = isVisible ? 0 : -15;

        return (
          <div
            key={sector.name}
            style={{
              display: 'flex',
              alignItems: 'center',
              padding: '6px 0',
              opacity,
              transform: `translateY(${transformY}px)`,
              transition: 'opacity 0.3s ease, transform 0.3s ease',
              borderBottom: '1px solid rgba(42,53,80,0.2)',
            }}
          >
            {/* 排名序号 */}
            <span
              style={{
                fontSize: 15,
                fontWeight: 700,
                color: i < 3 ? '#aabbcc' : '#556677',
                width: 24,
                fontVariantNumeric: 'tabular-nums',
              }}
            >
              {i + 1}
            </span>

            {/* 板块名称 */}
            <span
              style={{
                fontSize: 16,
                fontWeight: 600,
                color: '#ccddee',
                flex: 1,
                overflow: 'hidden',
                textOverflow: 'ellipsis',
                whiteSpace: 'nowrap',
              }}
            >
              {sector.name}
            </span>

            {/* 数值 */}
            <span
              style={{
                fontSize: 16,
                fontWeight: 700,
                color,
                fontVariantNumeric: 'tabular-nums',
                textShadow: `0 0 8px ${color}44`,
                minWidth: 76,
                textAlign: 'right',
              }}
            >
              {isPositive ? '+' : ''}
              {sector.net.toFixed(1)}亿 {arrow}
            </span>
          </div>
        );
      })}
    </div>
  );
};

export const RankingPanel: React.FC<RankingPanelProps> = ({ sectors, frame, totalFrames }) => {
  const inflowSectors = sectors.filter((s) => s.net >= 0).sort((a, b) => b.net - a.net);
  const outflowSectors = sectors.filter((s) => s.net < 0).sort((a, b) => a.net - b.net);

  const progress = frame / totalFrames;
  const inflowVisible = Math.min(
    inflowSectors.length,
    Math.floor(progress * inflowSectors.length * 1.6),
  );
  const outflowVisible = Math.min(
    outflowSectors.length,
    Math.floor(progress * outflowSectors.length * 1.6),
  );

  return (
    <div
      style={{
        position: 'absolute',
        left: PANEL.left,
        top: PANEL.top,
        width: PANEL.width,
        zIndex: 10,
        fontFamily: '"PingFang SC", "Helvetica Neue", sans-serif',
      }}
    >
      {/* ── 面板标题 ── */}
      <div
        style={{
          fontSize: 20,
          color: '#8899aa',
          fontWeight: 600,
          letterSpacing: 2,
          marginBottom: 12,
          paddingBottom: 6,
          borderBottom: '1px solid #2a3550',
        }}
      >
        资金排行
      </div>

      {inflowSectors.length > 0 && (
        <RankingGroup
          title="净流入 TOP"
          sectors={inflowSectors}
          isPositive={true}
          visibleCount={inflowVisible}
        />
      )}

      {outflowSectors.length > 0 && (
        <RankingGroup
          title="净流出 TOP"
          sectors={outflowSectors}
          isPositive={false}
          visibleCount={outflowVisible}
        />
      )}
    </div>
  );
};
