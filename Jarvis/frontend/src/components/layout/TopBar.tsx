import { useState } from 'react';

type Tab = {
  id: string;
  label: string;
  count?: number;
};

const TABS: Tab[] = [
  { id: 'overview', label: 'Overview' },
  { id: 'agents', label: 'Agents' },
  { id: 'approvals', label: 'Approvals', count: 0 },
  { id: 'tasks', label: 'Tasks' },
  { id: 'schedules', label: 'Schedules' },
  { id: 'usage', label: 'Usage' },
];

export function TopBar({ agentsOnline, onTabChange }: { agentsOnline: number; onTabChange: (id: string) => void }) {
  const [activeTab, setActiveTab] = useState('overview');

  return (
    <header className="flex items-center justify-between px-4 py-3 border-b border-teal-600/50 bg-[#0a0f14]/80 backdrop-blur z-20">
      <div className="flex items-center gap-4">
        <div className="flex items-center gap-2 text-cyan-300 font-bold uppercase tracking-wider text-sm">
          <span>AGENT OS</span>
          <div className="w-2 h-2 rounded-full bg-cyan-400 animate-pulse" />
        </div>
        <div className="flex items-center gap-2 text-xs text-slate-300">
          <span className={`w-2 h-2 rounded-full ${agentsOnline > 0 ? 'bg-cyan-400' : 'bg-slate-600'}`} />
          <span>{agentsOnline} agents online</span>
        </div>
      </div>

      <div className="flex items-center gap-1">
        {TABS.map((tab) => (
          <button
            key={tab.id}
            onClick={() => {
              setActiveTab(tab.id);
              onTabChange(tab.id);
            }}
            className={`px-3 py-1.5 text-xs uppercase tracking-wider border border-transparent rounded-md transition ${
              activeTab === tab.id
                ? 'bg-cyan-400/10 text-cyan-300 border-cyan-400/50'
                : 'text-slate-500 hover:text-slate-300 hover:border-slate-600/50'
            }`}
          >
            {tab.label}
            {tab.count !== undefined && tab.count > 0 && (
              <span className="ml-1 px-1.5 py-0.5 rounded bg-red-500 text-[10px] text-white">{tab.count}</span>
            )}
          </button>
        ))}
      </div>
    </header>
  );
}
