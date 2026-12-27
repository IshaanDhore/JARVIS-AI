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
    <section className="panel h-full flex flex-col">
      <div className="panel-header">
        <h3>System Limits</h3>
        <span className="status-chip online">ok</span>
      </div>
      <div className="p-4 space-y-3">
        <div className="flex justify-between text-xs mb-1">
          <span className="text-slate-400">VRAM</span>
          <span className="mono text-slate-300">{vramUsed.toFixed(1)} / {vramTotal} GB</span>
        </div>
        <div className="h-1.5 bg-slate-800 rounded overflow-hidden">
          <div className="h-full bg-teal-600" style={{ width: `${Math.min((vramUsed / vramTotal) * 100, 100)}%` }} />
        </div>
        <div className="flex justify-between text-xs mb-1">
          <span className="text-slate-400">RAM</span>
          <span className="mono text-slate-300">{ramUsed.toFixed(1)} / {ramTotal} GB</span>
        </div>
        <div className="h-1.5 bg-slate-800 rounded overflow-hidden">
          <div className="h-full bg-teal-600" style={{ width: `${Math.min((ramUsed / ramTotal) * 100, 100)}%` }} />
        </div>
        <div className="flex justify-between text-xs mb-1">
          <span className="text-slate-400">CPU</span>
          <span className="mono text-slate-300">{cpu.toFixed(0)} %</span>
        </div>
        <div className="h-1.5 bg-slate-800 rounded overflow-hidden">
          <div className="h-full bg-teal-600" style={{ width: `${Math.min(cpu, 100)}%` }} />
        </div>
      </div>
    </section>
  );
};
