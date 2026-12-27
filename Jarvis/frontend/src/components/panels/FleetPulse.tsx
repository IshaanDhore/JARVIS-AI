import React from 'react';

interface FleetPulseProps {
  telemetry: { tasks_per_hour?: number; context_use?: number; queue_depth?: number; success_rate?: number };
}

export const FleetPulse: React.FC<FleetPulseProps> = ({ telemetry }) => {
  const tph = telemetry.tasks_per_hour ?? 0;
  const cu = telemetry.context_use ?? 0;
  const qd = telemetry.queue_depth ?? 0;
  const sr = telemetry.success_rate ?? 0;

  return (
    <section className="panel h-full flex flex-col">
      <div className="panel-header">
        <h3>Fleet Pulse</h3>
        <span className="status-chip online">ok</span>
      </div>
      <div className="p-4 space-y-3">
        <div className="flex justify-between text-xs mb-1">
          <span className="text-slate-400">Tasks / hour</span>
          <span className="mono text-slate-300">{tph}</span>
        </div>
        <div className="flex justify-between text-xs mb-1">
          <span className="text-slate-400">Context use</span>
          <span className="mono text-slate-300">{cu.toFixed(0)} %</span>
        </div>
        <div className="flex justify-between text-xs mb-1">
          <span className="text-slate-400">Queue depth</span>
          <span className="mono text-slate-300">{qd}</span>
        </div>
        <div className="flex justify-between text-xs mb-1">
          <span className="text-slate-400">Success rate</span>
          <span className="mono text-slate-300">{sr.toFixed(0)} %</span>
        </div>
      </div>
    </section>
  );
};
