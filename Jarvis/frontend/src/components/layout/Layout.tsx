import React, { useEffect, useState } from 'react';
import { TopBar } from './TopBar';
import { ReactorRing } from './ReactorRing';
import { StatusChip } from './StatusChip';
import { VoiceControl } from './VoiceControl';
import { LocalOnlyToggle } from './LocalOnlyToggle';
import { SystemPulse } from './SystemPulse';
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
  const [voiceText, setVoiceText] = useState<string>('');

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
    if (ws.isOffline !== undefined) {
      setIsOffline(ws.isOffline);
    }
  }, [ws.isOffline]);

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

  const handleVoiceText = async (text: string) => {
    setVoiceText(text);
    if (token && ws.isConnected) {
      ws.send({ type: 'chat.send', conversation_id: 0, content: text });
    }
  };

  const agentsOnline = agents.filter((a) => a.status === 'online').length;

  if (authLoading) {
    return (
      <div className="flex items-center justify-center h-screen bg-[#040A14]">
        <div className="jarvis-hud-reticle" />
        <div className="jarvis-hud-heartbeat" />
        <div className="text-jarvis-accent jarvis-mono text-lg animate-[jarvis-pulse-glow_2s_ease-in-out_infinite]">Initializing JARVIS…</div>
      </div>
    );
  }

  return (
    <div className="flex flex-col h-screen overflow-hidden relative">
      {/* HUD backdrop (Open Ultron pattern) */}
      <div className="jarvis-hud-backdrop" aria-hidden="true" />
      <SystemPulse apiReachable={!isOffline} />

      {isOffline && (
        <div
          className="flex items-center gap-3 px-4 py-2 shrink-0 z-40"
          style={{
            background: 'color-mix(in srgb, var(--jarvis-red) 12%, transparent)',
            borderBottom: '1px solid color-mix(in srgb, var(--jarvis-red) 20%, transparent)',
            color: 'var(--jarvis-text)',
          }}
        >
          <span className="w-1.5 h-1.5 rounded-full shrink-0" style={{ background: 'var(--jarvis-red)' }} />
          <span className="jarvis-text-xs">Cannot reach JARVIS backend</span>
          <button
            onClick={() => window.location.reload()}
            className="text-jarvis-accent underline cursor-pointer ml-auto shrink-0 text-xs"
          >
            Reconnect
          </button>
        </div>
      )}

      <TopBar agentsOnline={agentsOnline} onTabChange={() => {}} />

      <div className="flex flex-1 min-h-0 relative z-10">
        {/* Voice control strip */}
        <div className="flex items-center justify-between px-4 py-2 bg-[#0A1426]/60 border-b border-jarvis-border/30 z-20 backdrop-blur">
          <LocalOnlyToggle />
          <div className="text-xs text-jarvis-text-tertiary jarvis-mono">
            {voiceText ? `Voice: "${voiceText}"` : 'Voice ready'}
          </div>
          <VoiceControl onTextResult={handleVoiceText} />
        </div>

        <div className="flex-1 flex overflow-hidden relative z-10">
          {/* Left column */}
          <div className="w-1/3 flex flex-col gap-3 p-3 overflow-y-auto">
            <div className="flex-1 min-h-[200px]">
              <div className="jarvis-hud-panel">
                <div className="px-4 py-3 border-b border-jarvis-border/50">
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-jarvis-accent">System Limits</h3>
                  <span className="status-chip online">ok</span>
                </div>
                <SystemLimits telemetry={telemetry} />
              </div>
            </div>
            <div className="h-64">
              <div className="jarvis-hud-panel">
                <div className="px-4 py-3 border-b border-jarvis-border/50">
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-jarvis-accent">Today / Schedule</h3>
                  <span className="status-chip online">ok</span>
                </div>
                <TodaySchedule />
              </div>
            </div>
            <div className="h-64">
              <div className="jarvis-hud-panel">
                <div className="px-4 py-3 border-b border-jarvis-border/50">
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-jarvis-accent">Fleet Pulse</h3>
                  <span className="status-chip online">ok</span>
                </div>
                <FleetPulse telemetry={telemetry} />
              </div>
            </div>
          </div>

          {/* Centre - reactor ring */}
          <div className="w-1/3 flex flex-col items-center justify-center gap-6 p-3">
            <div className="w-full max-w-[300px]">
              <ReactorRing state={ringState} />
            </div>
            <div className="text-center space-y-1">
              <div className="jarvis-text-xs uppercase tracking-wider text-jarvis-accent/70">System state</div>
              <div className="text-sm font-jarvis-mono text-jarvis-text-secondary">{ringState}</div>
              <StatusChip status={ringState} />
            </div>
          </div>

          {/* Right column */}
          <div className="w-1/3 flex flex-col gap-3 p-3 overflow-y-auto">
            <div className="flex-1 min-h-[200px]">
              <div className="jarvis-hud-panel">
                <div className="px-4 py-3 border-b border-jarvis-border/50">
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-jarvis-accent">Model Stats</h3>
                  <span className="status-chip online">ok</span>
                </div>
                <ModelStats telemetry={telemetry} />
              </div>
            </div>
            <div className="h-64">
              <div className="jarvis-hud-panel">
                <div className="px-4 py-3 border-b border-jarvis-border/50">
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-jarvis-accent">Agent Roster</h3>
                  <span className="status-chip online">{agentsOnline} online</span>
                </div>
                <AgentRoster agents={agents} />
              </div>
            </div>
            <div className="flex-1 min-h-[150px]">
              <div className="jarvis-hud-panel">
                <div className="px-4 py-3 border-b border-jarvis-border/50">
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-jarvis-accent">Activity</h3>
                  <span className="status-chip online">live</span>
                </div>
                <ActivityFeed activity={activity} />
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Bottom centre - Waiting On You */}
      <div className="h-20 border-t border-jarvis-border/30 flex items-center justify-center bg-[#040A14]/95 backdrop-blur z-30">
        <div className="w-[40%] max-w-[560px]">
          <div className="jarvis-hud-panel">
            <div className="px-4 py-3 border-b border-jarvis-border/50">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-jarvis-accent">Waiting On You</h3>
              <span className={`status-chip ${approvals.length > 0 ? 'online' : 'idle'}`}>
                {approvals.length > 0 ? 'pending' : 'clear'}
              </span>
            </div>
            <WaitingOnYou approvals={approvals} onApprove={handleApprove} onDeny={handleDeny} />
          </div>
        </div>
      </div>
    </div>
  );
};
