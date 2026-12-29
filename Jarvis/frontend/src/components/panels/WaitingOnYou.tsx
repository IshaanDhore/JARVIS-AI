import React from 'react';

interface WaitingOnYouProps {
  approvals: Array<{ id: number; tool: string; args: any; risk_level: string }>;
  onApprove: (id: number) => void;
  onDeny: (id: number) => void;
}

export const WaitingOnYou: React.FC<WaitingOnYouProps> = ({ approvals, onApprove, onDeny }) => (
  <div className="p-4">
    {approvals.length === 0 ? (
      <div className="empty-state-jarvis">
        <span>No approvals waiting</span>
      </div>
    ) : (
      <div className="space-y-2">
        {approvals.map((a) => (
          <div key={a.id} className="flex items-center justify-between px-2 py-2 bg-[#0B1220]/30 rounded border border-[#12406E]/50">
            <div className="flex-1">
              <div className="text-xs jarvis-mono text-jarvis-text-secondary">{a.tool}</div>
              <div className="text-[10px] text-jarvis-text-tertiary truncate max-w-xs">
                {JSON.stringify(a.args).slice(0, 80)}
              </div>
              <div className="text-[10px] text-jarvis-amber mt-0.5">
                Risk: {a.risk_level}
              </div>
            </div>
            <div className="flex gap-1">
              <button
                onClick={() => onApprove(a.id)}
                className="px-2 py-1 text-xs bg-jarvis-accent/20 text-jarvis-accent border border-jarvis-accent/50 rounded hover:bg-jarvis-accent/40"
              >
                Approve
              </button>
              <button
                onClick={() => onDeny(a.id)}
                className="px-2 py-1 text-xs bg-jarvis-red/20 text-jarvis-red border border-jarvis-red/50 rounded hover:bg-jarvis-red/40"
              >
                Deny
              </button>
            </div>
          </div>
        ))}
      </div>
    )}
  </div>
);
