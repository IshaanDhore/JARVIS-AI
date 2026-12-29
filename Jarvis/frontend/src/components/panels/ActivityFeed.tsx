import React from 'react';

interface ActivityFeedProps {
  activity: Array<{ agent: string; action: string; time: string }>;
}

export const ActivityFeed: React.FC<ActivityFeedProps> = ({ activity }) => (
  <div className="p-3 space-y-1 overflow-y-auto flex-1">
    {activity.length > 0 ? (
      activity.map((a, i) => (
        <div key={i} className="flex items-start gap-2 text-xs">
          <span className="text-jarvis-text-tertiary jarvis-mono w-16">{a.time}</span>
          <span className="text-jarvis-accent/70 jarvis-mono w-16">{a.agent}</span>
          <span className="text-jarvis-text-secondary">{a.action}</span>
        </div>
      ))
    ) : (
      <div className="text-[10px] text-jarvis-text-tertiary">No recent activity</div>
    )}
  </div>
);
