import React from 'react';

interface ModelStatsProps {
  telemetry: { tokens_per_sec?: number; response_time?: number; tokens_today?: number };
}

export const ModelStats: React.FC<ModelStatsProps> = ({ telemetry }) => {
  const tps = telemetry.tokens_per_sec ?? 0;
  const rt = telemetry.response_time ?? 0;
  const tt = telemetry.tokens_today ?? 0;

  return (
    <section className="panel h-full flex flex-col">
      <div className="panel-header">
        <h3>Model Stats</h3>
        <span className="status-chip online">ok</span>
      </div>
      <div className="p-4 space-y-3">
        <div className="flex justify-between text-xs mb-1">
          <span className="text-slate-400">Tokens/sec</span>
          <span className="mono text-slate-300">{tps.toFixed(1)}</span>
        </div>
        <div className="flex justify-between text-xs mb-1">
          <span className="text-slate-400">Response time</span>
          <span className="mono text-slate-300">{rt.toFixed(0)} ms</span>
        </div>
        <div className="flex justify-between text-xs mb-1">
          <span className="text-slate-400">Tokens today</span>
          <span className="mono text-slate-300">{tt.toLocaleString()}</span>
        </div>
        <div className="pt-2 border-t border-slate-800/50">
          <p className="text-xs text-slate-500">Model: qwen3:4b (local)</p>
          <p className="text-xs text-slate-500">Context: 4096</p>
        </div>
      </div>
    </section>
  );
};
