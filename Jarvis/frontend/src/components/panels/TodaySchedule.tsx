import React from 'react';

export const TodaySchedule: React.FC = () => (
  <section className="panel h-full flex flex-col">
    <div className="panel-header">
      <h3>Today / Schedule</h3>
      <span className="status-chip online">ok</span>
    </div>
    <div className="p-4">
      <div className="empty-state">
        <span>No scheduled jobs</span>
      </div>
    </div>
  </section>
);
