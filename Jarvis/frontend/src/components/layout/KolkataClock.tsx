import { useEffect, useState } from 'react';

const KOLKATA_OFFSET = 5.5 * 60 * 60 * 1000; // UTC+5:30

export function KolkataClock() {
  const [time, setTime] = useState<string>('');
  const [date, setDate] = useState<string>('');

  useEffect(() => {
    const tick = () => {
      const now = new Date(Date.now() + KOLKATA_OFFSET);
      setTime(now.toISOString().substr(11, 8));
      setDate(now.toISOString().substr(0, 10));
    };
    tick();
    const id = setInterval(tick, 1000);
    return () => clearInterval(id);
  }, []);

  const greeting = () => {
    const h = new Date(Date.now() + KOLKATA_OFFSET).getUTCHours();
    if (h < 12) return 'Good morning';
    if (h < 17) return 'Good afternoon';
    return 'Good evening';
  };

  return (
    <div className="flex items-center gap-3">
      <div className="text-xs jarvis-mono text-jarvis-accent">{greeting()}</div>
      <div className="text-sm font-jarvis-mono text-jarvis-accent">{time}</div>
      <div className="text-xs text-jarvis-text-tertiary">{date}</div>
    </div>
  );
}
