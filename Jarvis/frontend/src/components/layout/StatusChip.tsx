

export function StatusChip({ status }: { status: string }) {
  const variants: Record<string, string> = {
    online: 'text-cyan-300 border-cyan-400/50',
    idle: 'text-slate-400 border-slate-600/50',
    listening: 'text-amber-300 border-amber-400/50',
    thinking: 'text-amber-300 border-amber-400/50',
    speaking: 'text-cyan-300 border-cyan-400/50',
    offline: 'text-red-400 border-red-400/50',
  };
  return (
    <span className={`px-2 py-0.5 rounded text-[10px] uppercase tracking-wider border ${variants[status] || variants.idle}`}>
      {status}
    </span>
  );
}
