import React, { useEffect, useState } from 'react';
import { TopBar } from './TopBar';
import { ReactorRing } from './ReactorRing';
import { StatusChip } from './StatusChip';
import { SystemLimits } from '../panels/SystemLimits';
import { ModelStats } from '../panels/ModelStats';
import { AgentRoster } from '../panels/AgentRoster';
import { ActivityFeed } from '../panels/ActivityFeed';
import { FleetPulse } from '../panels/FleetPulse';
import { TodaySchedule } from '../panels/TodaySchedule';
import { WaitingOnYou } from '../panels/WaitingOnYou';
import { useWebSocket } from '../../hooks/useWebSocket';

type RingState = 'idle' | 'listening' | 'thinking' | 'speaking';

interface Telemetry {
  vram_used?: number;
  vram_total?: number;
  ram_used?: number;
  ram_total?: number;
  cpu?: number;
  tokens_per_sec?: number;
  response_time?: number;
  tokens_today?: number;
  tasks_per_hour?: number;
  context_use?: number;
  queue_depth?: number;
  success_rate?: number;
}

interface AgentStatus {
  id: string;
  name: string;
  role: string;
  status: 'online' | 'idle' | 'listening' | 'thinking' | 'speaking';
}

interface ApprovalItem {
  id: number;
  tool: string;
  args: any;
  risk_level: string;
}

export const Layout: React.FC = () => {
  const [token, setToken] = useState<string | null>(null);
  const [authLoading, setAuthLoading] = useState(true);
  const [ringState, setRingState] = useState<RingState>('idle');
  const [telemetry, setTelemetry] = useState<Telemetry>({});
  const [agents, setAgents] = useState<AgentStatus[]>([
    { id: 'jarvis', name: 'JARVIS', role: 'Orchestrator', status: 'online' },
    { id: 'forge', name: 'FORGE', role: 'Code', status: 'idle' },
    { id: 'patch', name: 'PATCH', role: 'QA / Tests', status: 'idle' },
    { id: 'scout', name: 'SCOUT', role: 'Research', status: 'idle' },
    { id: 'quill', name: 'QUILL', role: 'Writing', status: 'idle' },
    { id: 'relay', name: 'RELAY', role: 'Messages', status: 'idle' },
    { id: 'ledger', name: 'LEDGER', role: 'Expenses', status: 'idle' },
  ]);
  const [activity, setActivity] = useState<Array<{ agent: string; action: string; time: string }>>([]);
  const [approvals, setApprovals] = useState<ApprovalItem[]>([]);
  const [isOffline, setIsOffline] = useState(false);

  // Auth: get pairing code, exchange for token
  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const codeRes = await fetch('/pairing-code');
        const codeData = await codeRes.json();
        const code = codeData.code as string;

        const tokenRes = await fetch('/exchange-token', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ code }),
        });
        const tokenData = await tokenRes.json();
        const t = tokenData.token as string;

        if (!cancelled) {
          setToken(t);
          setAuthLoading(false);
        }
      } catch (err) {
        console.error('Auth failed:', err);
        if (!cancelled) {
          setAuthLoading(false);
        }
      }
    })();
    return () => { cancelled = true; };
  }, []);

  const ws = useWebSocket('ws://127.0.0.1:8000/ws', token);

  useEffect(() => {
    if (!ws.isConnected || !ws.isOffline !== undefined) {
      setIsOffline(ws.isOffline);
    }
  }, [ws.isConnected, ws.isOffline]);

  // Listen for WebSocket events
  useEffect(() => {
    ws.on('telemetry', (data: any) => {
      setTelemetry((prev) => ({ ...prev, ...data }));
    });

    ws.on('system.limits', (data: any) => {
      setTelemetry((prev) => ({
        ...prev,
        vram_used: data.vram,
        ram_used: data.ram,
        cpu: data.cpu,
      }));
    });

    ws.on('activity', (data: any) => {
      setActivity((prev) => [
        { agent: data.agent, action: data.action, time: data.time || new Date().toLocaleTimeString() },
        ...prev.slice(0, 9),
      ]);
    });

    ws.on('job.status', (data: any) => {
      setAgents((prev) =>
        prev.map((a) => (a.id === data.agent ? { ...a, status: data.status as RingState } : a))
      );
      setRingState(data.status as RingState);
    });

    ws.on('tool.call.approval_required', (data: any) => {
      setApprovals((prev) => [
        ...prev,
        { id: data.approval_id, tool: data.tool, args: data.args, risk_level: data.risk_level },
      ]);
      setRingState('thinking');
    });

    ws.on('approval.responded', (data: any) => {
      setApprovals((prev) => prev.filter((a) => a.id !== data.approval_id));
    });

    ws.on('chat.message', (data: any) => {
      if (data.role === 'assistant') {
        setRingState('speaking');
        setActivity((prev) => [
          { agent: 'JARVIS', action: data.content.slice(0, 60), time: new Date().toLocaleTimeString() },
          ...prev.slice(0, 9),
        ]);
      }
    });

    ws.on('chat.done', () => {
      setRingState('idle');
    });

    ws.on('offline', () => {
      setIsOffline(true);
    });

    ws.on('reconnected', () => {
      setIsOffline(false);
    });
  }, [ws]);

  const handleApprove = (id: number) => {
    ws.send({ type: 'approval.respond', approval_id: id, action: 'approve' });
  };

  const handleDeny = (id: number) => {
    ws.send({ type: 'approval.respond', approval_id: id, action: 'deny' });
  };

  const agentsOnline = agents.filter((a) => a.status === 'online').length;

  if (authLoading) {
    return (
      <div className="flex items-center justify-center h-screen bg-[#05090d]">
        <div className="text-cyan-300 font-mono text-lg animate-pulse">Initializing JARVIS...</div>
      </div>
    );
  }

  return (
    <div className="flex flex-col h-screen overflow-hidden relative">
      <div className="absolute inset-0 z-0" style={{ opacity: 0.03 }}>
        <svg width="100%" height="100%">
          <defs>
            <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">
              <path d="M 40 0 L 0 0 0 40" fill="none" stroke="teal" stroke-width="0.5" />
            </pattern>
          </defs>
          <rect width="100%" height="100%" fill="url(#grid)" />
        </svg>
      </div>

      {isOffline && (
        <div className="absolute top-0 left-0 right-0 z-50 bg-red-900/90 text-white text-xs px-4 py-2 flex items-center justify-center gap-2">
          <span>● Offline</span>
          <span>Laptop unreachable — reconnecting…</span>
        </div>
      )}

      <TopBar agentsOnline={agentsOnline} onTabChange={() => {}} />

      <div className="flex-1 flex overflow-hidden relative z-10">
        <div className="w-1/3 flex flex-col gap-3 p-3 overflow-y-auto">
          <div className="flex-1 min-h-[200px]">
            <SystemLimits telemetry={telemetry} />
          </div>
          <div className="h-64">
            <TodaySchedule />
          </div>
          <div className="h-64">
            <FleetPulse telemetry={telemetry} />
          </div>
        </div>

        <div className="w-1/3 flex flex-col items-center justify-center gap-6 p-3">
          <div className="w-full max-w-[300px]">
            <ReactorRing state={ringState} />
          </div>
          <div className="text-center space-y-1">
            <div className="text-xs uppercase tracking-wider text-cyan-300/70">System state</div>
            <div className="text-sm font-mono text-slate-300">{ringState}</div>
            <StatusChip status={ringState} />
          </div>
        </div>

        <div className="w-1/3 flex flex-col gap-3 p-3 overflow-y-auto">
          <div className="flex-1 min-h-[200px]">
            <ModelStats telemetry={telemetry} />
          </div>
          <div className="h-64">
            <AgentRoster agents={agents} />
          </div>
          <div className="flex-1 min-h-[150px]">
            <ActivityFeed activity={activity} />
          </div>
        </div>
      </div>

      <div className="h-16 border-t border-teal-600/30 flex items-center justify-center bg-[#05090d]/90 backdrop-blur z-20">
        <div className="w-[40%] max-w-[560px]">
          <WaitingOnYou approvals={approvals} onApprove={handleApprove} onDeny={handleDeny} />
        </div>
      </div>
    </div>
  );
};
