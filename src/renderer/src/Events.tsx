import React, { useMemo } from 'react';
import type { SectorData } from './types';

interface EventsProps {
  sectors: SectorData[];
  frame: number;
  totalFrames: number;
}

interface MarketEvent {
  frame: number;
  text: string;
  subtext: string;
}

/* ── 从板块数据生成关键市场事件 ── */
function generateEvents(
  sectors: SectorData[],
  totalFrames: number,
): MarketEvent[] {
  const events: MarketEvent[] = [];

  // 开盘事件
  events.push({
    frame: Math.round(totalFrames * 0.02),
    text: 'A股 开盘',
    subtext: '主力资金持续流入',
  });

  // 找出正负最大的板块
  let maxPos = { name: '', net: -Infinity };
  let maxNeg = { name: '', net: Infinity };
  for (const s of sectors) {
    if (s.net > maxPos.net) maxPos = { name: s.name, net: s.net };
    if (s.net < maxNeg.net) maxNeg = { name: s.name, net: s.net };
  }

  // 最强板块事件
  if (maxPos.net > 20) {
    events.push({
      frame: Math.round(totalFrames * 0.35),
      text: `${maxPos.name} 持续走强`,
      subtext: `主力资金净流入 ${maxPos.net.toFixed(1)} 亿，资金加速涌入`,
    });
  }

  // 最弱板块事件
  if (maxNeg.net < -20) {
    events.push({
      frame: Math.round(totalFrames * 0.60),
      text: `${maxNeg.name} 承压调整`,
      subtext: `主力净流出 ${Math.abs(maxNeg.net).toFixed(1)} 亿，资金离场观望`,
    });
  }

  // 收盘事件
  events.push({
    frame: Math.round(totalFrames * 0.92),
    text: '收盘',
    subtext: '今日板块情绪分化明显',
  });

  return events;
}

export const Events: React.FC<EventsProps> = ({
  sectors,
  frame,
  totalFrames,
}) => {
  const marketEvents = useMemo(
    () => generateEvents(sectors, totalFrames),
    [sectors, totalFrames],
  );

  const FADE_IN = 12;
  const HOLD = 50;
  const FADE_OUT = 12;

  const activeEvent = marketEvents.find((ev) => {
    const start = ev.frame;
    const end = ev.frame + FADE_IN + HOLD + FADE_OUT;
    return frame >= start && frame < end;
  });

  if (!activeEvent) return null;

  const localFrame = frame - activeEvent.frame;
  let opacity = 0;
  let translateY = 20;

  if (localFrame < FADE_IN) {
    opacity = localFrame / FADE_IN;
    translateY = 20 - (localFrame / FADE_IN) * 20;
  } else if (localFrame < FADE_IN + HOLD) {
    opacity = 1;
    translateY = 0;
  } else if (localFrame < FADE_IN + HOLD + FADE_OUT) {
    const fadeProgress =
      (localFrame - FADE_IN - HOLD) / FADE_OUT;
    opacity = 1 - fadeProgress;
    translateY = 0 - fadeProgress * 10;
  }

  return (
    <div
      style={{
        position: 'absolute',
        left: 50,
        bottom: 60,
        zIndex: 20,
        opacity,
        transform: `translateY(${translateY}px)`,
        fontFamily: '"Helvetica Neue", "PingFang SC", sans-serif',
      }}
    >
      {/* 时间线指示器 */}
      <div
        style={{
          width: 3,
          height: 50,
          background: 'linear-gradient(180deg, #4a80d0, rgba(74,128,208,0))',
          position: 'absolute',
          left: 0,
          top: -8,
          borderRadius: 2,
        }}
      />

      {/* 事件容器 */}
      <div
        style={{
          marginLeft: 16,
          padding: '10px 18px',
          background: 'rgba(10,15,26,0.85)',
          borderLeft: '3px solid #4a80d0',
          borderRadius: '0 6px 6px 0',
          backdropFilter: 'blur(8px)',
        }}
      >
        <div
          style={{
            fontSize: 26,
            fontWeight: 700,
            color: '#ddeeff',
            letterSpacing: 2,
            marginBottom: 4,
          }}
        >
          {activeEvent.text}
        </div>
        <div style={{ fontSize: 18, color: '#8899aa', fontWeight: 400 }}>
          {activeEvent.subtext}
        </div>
      </div>
    </div>
  );
};
