import React from 'react';
import { AbsoluteFill, useCurrentFrame, useVideoConfig, getInputProps } from 'remotion';
import { Background } from './Background';
import { Header } from './Header';
import { Chart } from './Chart';
import { RankingPanel } from './RankingPanel';
import { Events } from './Events';
import { Particles } from './Particles';
import type { BloombergVideoProps } from './types';

export const BloombergVideo: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const inputProps = (getInputProps() ?? {}) as unknown as BloombergVideoProps;

  const dateStr = inputProps.dateStr || '2026-05-11';
  const displayDate = inputProps.displayDate || '05-11';
  const typeLabel = inputProps.typeLabel || '行业';
  const sectors = inputProps.sectors || [];
  const totalFrames = inputProps.totalFrames || durationInFrames;

  return (
    <AbsoluteFill>
      <div style={{ transform: 'scale(2)', transformOrigin: 'top left', width: 1080, height: 1920 }}>
        <Background frame={frame} totalFrames={totalFrames} />
        <Header displayDate={displayDate} typeLabel={typeLabel} />
        <Particles frame={frame} />
        <Chart sectors={sectors} frame={frame} totalFrames={totalFrames} />
        <RankingPanel sectors={sectors} frame={frame} totalFrames={totalFrames} />
        <Events sectors={sectors} frame={frame} totalFrames={totalFrames} />
      </div>
    </AbsoluteFill>
  );
};
