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
    <div className="p-4 space-y-3">
      <div className="flex justify-between text-xs mb-1">
        <span className="text-jarvis-text-tertiary">Tasks / hour</span>
        <span className="jarvis-mono text-jarvis-text-secondary">{tph}</span>
      </div>
      <div className="flex justify-between text-xs mb-1">
        <span className="text-jarvis-text-tertiary">Context use</span>
        <span className="jarvis-mono text-jarvis-text-secondary">{cu.toFixed(0)} %</span>
      </div>
      <div className="flex justify-between text-xs mb-1">
        <span className="text-jarvis-text-tertiary">Queue depth</span>
        <span className="jarvis-mono text-jarvis-text-secondary">{qd}</span>
      </div>
      <div className="flex justify-between text-xs mb-1">
        <span className="text-jarvis-text-tertiary">Success rate</span>
        <span className="jarvis-mono text-jarvis-text-secondary">{sr.toFixed(0)} %</span>
      </div>
    </div>
  );
};
