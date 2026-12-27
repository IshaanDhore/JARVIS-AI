import React from 'react';

interface WaitingOnYouProps {
  approvals: Array<{ id: number; tool: string; args: any; risk_level: string }>;
  onApprove: (id: number) => void;
  onDeny: (id: number) => void;
}

export const WaitingOnYou: React.FC<WaitingOnYouProps> = ({ approvals, onApprove, onDeny }) => (
  <section className="panel">
    <div className="panel-header">
      <h3>Waiting On You</h3>
      <span className={`status-chip ${approvals.length > 0 ? 'online' : 'idle'}`}>
        {approvals.length > 0 ? 'pending' : 'clear'}
      </span>
    </div>
    <div className="p-4">
      {approvals.length === 0 ? (
        <div className="empty-state">
          <span>No approvals waiting</span>
        </div>
      ) : (
        <div className="space-y-2">
          {approvals.map((a) => (
            <div key={a.id} className="flex items-center justify-between px-2 py-2 bg-slate-800/30 rounded border border-slate-700/50">
              <div className="flex-1">
                <div className="text-xs font-mono text-slate-300">{a.tool}</div>
                <div className="text-[10px] text-slate-500 truncate max-w-xs">
                  {JSON.stringify(a.args).slice(0, 80)}
                </div>
                <div className="text-[10px] text-amber-400 mt-0.5">
                  Risk: {a.risk_level}
                </div>
              </div>
              <div className="flex gap-1">
                <button
                  onClick={() => onApprove(a.id)}
                  className="px-2 py-1 text-xs bg-cyan-600/20 text-cyan-300 border border-cyan-600/50 rounded hover:bg-cyan-600/40"
                >
                  Approve
                </button>
                <button
                  onClick={() => onDeny(a.id)}
                  className="px-2 py-1 text-xs bg-red-600/20 text-red-300 border border-red-600/50 rounded hover:bg-red-600/40"
                >
                  Deny
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  </section>
);
