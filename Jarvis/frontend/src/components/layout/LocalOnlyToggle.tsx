import React, { useEffect, useState } from 'react';

export const LocalOnlyToggle: React.FC = () => {
  const [localOnly, setLocalOnly] = useState(false);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetch('/voice/local-only')
      .then((r) => r.json())
      .then((data) => setLocalOnly(data.local_only || false))
      .catch((err) => console.error('Local-only status failed:', err));
  }, []);

  const toggle = async () => {
    setLoading(true);
    try {
      const res = await fetch('/voice/local-only', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ enabled: !localOnly }),
      });
      const data = await res.json();
      setLocalOnly(data.local_only || false);
    } catch (err) {
      console.error('Local-only toggle failed:', err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <button
      onClick={toggle}
      disabled={loading}
      className={`flex items-center gap-2 px-3 py-1.5 rounded text-xs uppercase tracking-wider border transition ${
        localOnly
          ? 'bg-amber-900/30 text-amber-300 border-amber-500/50 hover:bg-amber-900/50'
          : 'bg-transparent text-slate-400 border-slate-600/50 hover:text-accent hover:border-accent/50'
      }`}
    >
      <span className={`w-3 h-3 rounded-full ${localOnly ? 'bg-amber-500' : 'bg-slate-600'}`} />
      <span>{localOnly ? 'LOCAL ONLY: ON' : 'LOCAL ONLY: OFF'}</span>
    </button>
  );
};
