export function StatusChip({ status }: { status: string }) {
  const variants: Record<string, string> = {
    online: 'text-jarvis-accent border-jarvis-accent/50',
    idle: 'text-jarvis-text-tertiary border-jarvis-border/50',
    listening: 'text-jarvis-amber border-jarvis-amber/50',
    thinking: 'text-jarvis-amber border-jarvis-amber/50',
    speaking: 'text-jarvis-accent border-jarvis-accent/50',
    offline: 'text-jarvis-red border-jarvis-red/50',
  };
  return (
    <span className={`px-2 py-0.5 rounded text-[10px] uppercase tracking-wider border ${variants[status] || variants.idle}`}>
      {status}
    </span>
  );
}
