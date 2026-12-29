import React from 'react';

interface AgentRosterProps {
  agents: Array<{ id: string; name: string; role: string; status: string }>;
}

export const AgentRoster: React.FC<AgentRosterProps> = ({ agents }) => (
  <div className="p-3 space-y-1">
    {agents.map((a) => (
      <div
        key={a.id}
        className="flex items-center justify-between px-2 py-1.5 border-b border-[#12406E]/30 last:border-0"
      >
        <div className="flex items-center gap-2">
          <span className={`w-1.5 h-1.5 rounded-full ${a.status === 'online' ? 'bg-jarvis-accent' : 'bg-jarvis-text-tertiary/30'}`} />
          <span className="text-xs jarvis-mono text-jarvis-text-secondary">{a.name}</span>
        </div>
        <span className="text-[10px] text-jarvis-text-tertiary">{a.role}</span>
        <span
          className={`px-2 py-0.5 rounded text-[10px] uppercase tracking-wider border ${
            a.status === 'online'
              ? 'text-jarvis-accent border-jarvis-accent/50'
              : 'text-jarvis-text-tertiary border-jarvis-border/50'
          }`}
        >
          {a.status}
        </span>
      </div>
    ))}
  </div>
);
