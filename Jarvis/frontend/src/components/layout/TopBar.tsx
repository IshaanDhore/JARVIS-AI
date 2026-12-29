import { useState } from 'react';
import { KolkataClock } from './KolkataClock';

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
    <header className="flex items-center justify-between px-4 py-3 border-b border-jarvis-border/50 bg-[#0A1426]/80 backdrop-blur z-20">
      <div className="flex items-center gap-4">
        <div className="flex items-center gap-2 text-jarvis-accent font-bold uppercase tracking-wider text-sm">
          <span>JARVIS OS</span>
          <div className="w-2 h-2 rounded-full bg-jarvis-accent animate-[jarvis-pulse-glow_2s_ease-in-out_infinite]" />
        </div>
        <div className="flex items-center gap-2 text-xs text-jarvis-text-secondary">
          <span className={`w-2 h-2 rounded-full ${agentsOnline > 0 ? 'bg-jarvis-accent' : 'bg-jarvis-text-tertiary/30'}`} />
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
                ? 'bg-jarvis-accent/10 text-jarvis-accent border-jarvis-accent/50'
                : 'text-jarvis-text-tertiary hover:text-jarvis-text-secondary hover:border-jarvis-border/50'
            }`}
          >
            {tab.label}
            {tab.count !== undefined && tab.count > 0 && (
              <span className="ml-1 px-1.5 py-0.5 rounded bg-jarvis-red text-[10px] text-jarvis-text-inverse">{tab.count}</span>
            )}
          </button>
        ))}
      </div>
      <KolkataClock />
    </header>
  );
}
