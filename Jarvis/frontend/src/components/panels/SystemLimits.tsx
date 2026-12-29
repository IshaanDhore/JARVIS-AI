import React from 'react';

interface SystemLimitsProps {
  telemetry: { vram_used?: number; vram_total?: number; ram_used?: number; ram_total?: number; cpu?: number };
}

export const SystemLimits: React.FC<SystemLimitsProps> = ({ telemetry }) => {
  const vramUsed = telemetry.vram_used ?? 0;
  const vramTotal = 4;
  const ramUsed = telemetry.ram_used ?? 0;
  const ramTotal = 8;
  const cpu = telemetry.cpu ?? 0;

  return (
    <div className="p-4 space-y-3">
      <div className="flex justify-between text-xs mb-1">
        <span className="text-jarvis-text-tertiary">VRAM</span>
        <span className="jarvis-mono text-jarvis-text-secondary">{vramUsed.toFixed(1)} / {vramTotal} GB</span>
      </div>
      <div className="h-1.5 bg-[#0B1220] rounded overflow-hidden jarvis-hud-shimmer">
        <div className="h-full bg-jarvis-accent" style={{ width: `${Math.min((vramUsed / vramTotal) * 100, 100)}%` }} />
      </div>
      <div className="flex justify-between text-xs mb-1">
        <span className="text-jarvis-text-tertiary">RAM</span>
        <span className="jarvis-mono text-jarvis-text-secondary">{ramUsed.toFixed(1)} / {ramTotal} GB</span>
      </div>
      <div className="h-1.5 bg-[#0B1220] rounded overflow-hidden jarvis-hud-shimmer">
        <div className="h-full bg-jarvis-accent" style={{ width: `${Math.min((ramUsed / ramTotal) * 100, 100)}%` }} />
      </div>
      <div className="flex justify-between text-xs mb-1">
        <span className="text-jarvis-text-tertiary">CPU</span>
        <span className="jarvis-mono text-jarvis-text-secondary">{cpu.toFixed(0)} %</span>
      </div>
      <div className="h-1.5 bg-[#0B1220] rounded overflow-hidden jarvis-hud-shimmer">
        <div className="h-full bg-jarvis-accent" style={{ width: `${Math.min(cpu, 100)}%` }} />
      </div>
    </div>
  );
};
