import { useRef, useEffect, useState } from 'react';

type RingState = 'idle' | 'listening' | 'thinking' | 'speaking';

export function ReactorRing({ state }: { state: RingState }) {
  const containerRef = useRef<HTMLDivElement>(null);
  const [size, setSize] = useState(240);

  useEffect(() => {
    const update = () => {
      if (containerRef.current) {
        const rect = containerRef.current.getBoundingClientRect();
        setSize(Math.min(rect.width, rect.height) || 240);
      }
    };
    update();
    const ro = new ResizeObserver(update);
    if (containerRef.current) {
      ro.observe(containerRef.current);
    }
    return () => ro.disconnect();
  }, []);

  const colorMap: Record<RingState, string> = {
    idle: 'var(--jarvis-border)',
    listening: 'var(--jarvis-amber)',
    thinking: 'var(--jarvis-amber)',
    speaking: 'var(--jarvis-accent)',
  };

  const glowMap: Record<RingState, string> = {
    idle: 'transparent',
    listening: 'rgba(245, 194, 66, 0.25)',
    thinking: 'rgba(245, 194, 66, 0.25)',
    speaking: 'rgba(30, 144, 255, 0.35)',
  };

  return (
    <div
      ref={containerRef}
      className="relative flex items-center justify-center"
      style={{ width: size, height: size, margin: '0 auto' }}
    >
      <svg
        className="w-full h-full"
        viewBox="0 0 240 240"
        style={{
          filter: 'drop-shadow(0 0 8px ' + glowMap[state] + ')',
          transition: 'filter 0.3s ease',
        }}
      >
        {/* outer segmented arc */}
        <path
          d="M120,20 A100,100 0 0,1 200,120 A100,100 0 0,1 120,220 A100,100 0 0,1 40,120 A100,100 0 0,1 120,20 Z"
          fill="none"
          stroke={colorMap[state]}
          strokeWidth="4"
          strokeDasharray="28 14"
          className="transition-colors"
          style={{
            animation:
              state === 'idle'
                ? 'rotateIdle 12s linear infinite'
                : state === 'speaking'
                  ? 'rotateSpeak 6s linear infinite'
                  : 'rotateThink 9s linear infinite',
            opacity: state === 'idle' ? 0.4 : 1,
          }}
        />
        {/* inner core */}
        <circle
          cx="120"
          cy="120"
          r="22"
          fill="none"
          stroke={colorMap[state]}
          strokeWidth="2"
          style={{
            animation:
              state === 'speaking' ? 'pulse 2s ease-in-out infinite' : state === 'thinking' ? 'pulse 3s ease-in-out infinite' : 'none',
          }}
        />
        {/* center label */}
        <text
          x="120"
          y="124"
          textAnchor="middle"
          fill={colorMap[state]}
          fontFamily="'SFMono-Regular', Consolas, monospace"
          fontSize="10"
          fontWeight="600"
          letterSpacing="0.05em"
        >
          {state.charAt(0).toUpperCase() + state.slice(1)}
        </text>
      </svg>
    </div>
  );
}
