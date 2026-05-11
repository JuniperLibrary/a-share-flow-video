import React from 'react';

interface HeaderProps {
  displayDate: string;
  typeLabel: string;
}

const TITLE_CHARS = ['板', '块', '情', '绪', '流'];
const CHAR_COLORS = ['#f87171', '#fb923c', '#fbbf24', '#4ade80', '#2dd4bf'];

export const Header: React.FC<HeaderProps> = ({ displayDate, typeLabel }) => {
  return (
    <div
      style={{
        position: 'absolute',
        top: 0,
        left: 0,
        width: 1080,
        height: 180,
        zIndex: 10,
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
      }}
    >
      {/* 类型标签 + 日期 */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: 16,
          marginBottom: 8,
        }}
      >
        {/* 类型标签 */}
        <div
          style={{
            color: '#4ade80',
            fontSize: 22,
            fontWeight: 500,
            padding: '4px 12px',
            borderRadius: 4,
            backgroundColor: '#4ade8015',
            border: '1px solid #4ade8033',
            fontFamily: '"PingFang SC", "Microsoft YaHei", sans-serif',
          }}
        >
          {typeLabel}
        </div>

        {/* 日期 */}
        <div
          style={{
            color: '#8899aa',
            fontSize: 30,
            fontWeight: 400,
            letterSpacing: 4,
            fontFamily: '"Helvetica Neue", Arial, sans-serif',
          }}
        >
          {displayDate}
        </div>
      </div>

      {/* 板块情绪流 — 逐字彩色渐变 */}
      <div style={{ display: 'flex', gap: 6 }}>
        {TITLE_CHARS.map((ch, i) => (
          <span
            key={i}
            style={{
              color: CHAR_COLORS[i],
              fontSize: 52,
              fontWeight: 700,
              fontFamily: '"PingFang SC", "Microsoft YaHei", sans-serif',
              lineHeight: 1,
              textShadow: `0 0 20px ${CHAR_COLORS[i]}44`,
            }}
          >
            {ch}
          </span>
        ))}
      </div>
    </div>
  );
};
