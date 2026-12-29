import React from 'react';

interface ModelStatsProps {
  telemetry: { tokens_per_sec?: number; response_time?: number; tokens_today?: number };
}

export const ModelStats: React.FC<ModelStatsProps> = ({ telemetry }) => {
  const tps = telemetry.tokens_per_sec ?? 0;
  const rt = telemetry.response_time ?? 0;
  const tt = telemetry.tokens_today ?? 0;

  return (
    <div className="p-4 space-y-3">
      <div className="flex justify-between text-xs mb-1">
        <span className="text-jarvis-text-tertiary">Tokens/sec</span>
        <span className="jarvis-mono text-jarvis-text-secondary">{tps.toFixed(1)}</span>
      </div>
      <div className="flex justify-between text-xs mb-1">
        <span className="text-jarvis-text-tertiary">Response time</span>
        <span className="jarvis-mono text-jarvis-text-secondary">{rt.toFixed(0)} ms</span>
      </div>
      <div className="flex justify-between text-xs mb-1">
        <span className="text-jarvis-text-tertiary">Tokens today</span>
        <span className="jarvis-mono text-jarvis-text-secondary">{tt.toLocaleString()}</span>
      </div>
      <div className="pt-2 border-t border-[#12406E]/50">
        <p className="text-xs text-jarvis-text-tertiary">Model: qwen3:4b (local)</p>
        <p className="text-xs text-jarvis-text-tertiary">Context: 4096</p>
      </div>
    </div>
  );
};
