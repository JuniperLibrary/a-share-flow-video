import React, { useMemo } from 'react';

interface ParticlesProps {
  frame: number;
}

interface Particle {
  x: number;
  startY: number;
  size: number;
  speed: number;
  opacity: number;
  delay: number;
}

/* ── 种子随机数生成器 ── */
function createRNG(seed: number) {
  let s = seed | 0;
  return () => {
    s = (s * 1664525 + 1013904223) | 0;
    return (s >>> 0) / 4294967296;
  };
}

/* ── 生成确定性的粒子群 ── */
function generateParticles(count: number): Particle[] {
  const rng = createRNG(420);
  const particles: Particle[] = [];
  for (let i = 0; i < count; i++) {
    particles.push({
      x: rng() * 1080,
      startY: rng() * 1920,
      size: rng() * 2 + 0.5,
      speed: rng() * 0.3 + 0.08,
      opacity: rng() * 0.4 + 0.05,
      delay: rng() * 300,
    });
  }
  return particles;
}

const PARTICLE_COUNT = 80;
const CYCLE_FRAMES = 600;

export const Particles: React.FC<ParticlesProps> = ({ frame }) => {
  const particles = useMemo(() => generateParticles(PARTICLE_COUNT), []);

  return (
    <svg
      width={1080}
      height={1920}
      style={{
        position: 'absolute',
        top: 0,
        left: 0,
        zIndex: 2,
        pointerEvents: 'none',
      }}
    >
      {particles.map((p, i) => {
        // 循环滚动：从 startY 向上移动，到底部后回到顶部
        const offset = (frame + p.delay) % CYCLE_FRAMES;
        const progress = offset / CYCLE_FRAMES;
        const y = (p.startY + progress * 1920) % 1920;

        return (
          <circle
            key={i}
            cx={p.x}
            cy={y}
            r={p.size}
            fill="#6a8ab0"
            opacity={p.opacity}
          />
        );
      })}
    </svg>
  );
};
