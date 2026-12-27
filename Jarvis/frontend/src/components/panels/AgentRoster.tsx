import React from 'react';

interface AgentRosterProps {
  agents: Array<{ id: string; name: string; role: string; status: string }>;
}

export const AgentRoster: React.FC<AgentRosterProps> = ({ agents }) => (
  <section className="panel h-full flex flex-col">
    <div className="panel-header">
      <h3>Agent Roster</h3>
      <span className="status-chip online">
        {agents.filter((a) => a.status === 'online').length} online
      </span>
    </div>
    <div className="p-3 space-y-1">
      {agents.map((a) => (
        <div
          key={a.id}
          className="flex items-center justify-between px-2 py-1.5 border-b border-slate-800/30 last:border-0"
        >
          <div className="flex items-center gap-2">
            <span className={`w-1.5 h-1.5 rounded-full ${a.status === 'online' ? 'bg-cyan-400' : 'bg-slate-600'}`} />
            <span className="text-xs font-mono text-slate-300">{a.name}</span>
          </div>
          <span className="text-[10px] text-slate-500">{a.role}</span>
          <span className={`px-2 py-0.5 rounded text-[10px] uppercase tracking-wider border ${a.status === 'online' ? 'text-cyan-300 border-cyan-400/50' : 'text-slate-400 border-slate-600/50'}`}>
            {a.status}
          </span>
        </div>
      ))}
    </div>
  </section>
);

