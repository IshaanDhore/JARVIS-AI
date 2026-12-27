import React from 'react';

interface ActivityFeedProps {
  activity: Array<{ agent: string; action: string; time: string }>;
}

export const ActivityFeed: React.FC<ActivityFeedProps> = ({ activity }) => (
  <section className="panel h-full flex flex-col">
    <div className="panel-header">
      <h3>Activity</h3>
      <span className="status-chip online">live</span>
    </div>
    <div className="p-3 space-y-1 overflow-y-auto flex-1">
      {activity.length > 0 ? (
        activity.map((a, i) => (
          <div key={i} className="flex items-start gap-2 text-xs">
            <span className="text-slate-500 mono w-16">{a.time}</span>
            <span className="text-cyan-300/70 mono w-16">{a.agent}</span>
            <span className="text-slate-300">{a.action}</span>
          </div>
        ))
      ) : (
        <div className="text-[10px] text-slate-600">No recent activity</div>
      )}
    </div>
  </section>
);
