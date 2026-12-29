import { useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react';
import { ArrowUp, Camera, Crosshair, GraduationCap, MessageSquareText, Mic, Orbit, PersonStanding, Settings2, Square, X } from 'lucide-react';

type Phase = 'idle' | 'listening' | 'thinking' | 'speaking';
type Line = { role: 'user' | 'jarvis' | 'system'; text: string };
export type Sheet = 'chat' | 'activity' | 'pc';

const IDEAS = ['Plan my day', "What's in the news today?", 'Explain something new to me'];

function greeting(name: string) {
  const h = new Date().getHours();
  return `Good ${h < 12 ? 'morning' : h < 18 ? 'afternoon' : 'evening'}${name ? `, ${name}` : ''}`;
}

export function PhoneHud(p: {
  phase: Phase;
  linked: boolean;
  local: boolean;
  log: Line[];
  heard: string;
  callMe: string;
  look: 'orb' | 'humanoid';
  waking: boolean;
  update: boolean;
  vision: boolean;
  pilot: boolean;
  pilotCard: 'old' | 'off' | 'ready' | null;
  onPilot: () => void;
  onPilotCard: (next: 'close' | 'start' | 'coffee') => void;
  draft: string;
  orb: ReactNode;
  activity: ReactNode;
  pc: ReactNode;
  sheet: Sheet | null;
  onSheet: (s: Sheet | null) => void;
  onLook: () => void;
  onVision: () => void;
  onSettings: () => void;
  onCore: () => void;
  onDraft: (s: string) => void;
  onAsk: (s: string) => void;
}) {
  const { phase, log } = p;
  const chatRef = useRef<HTMLDivElement>(null);
  const [talked, setTalked] = useState(false);
  useEffect(() => {
    if (phase === 'thinking' || phase === 'speaking') setTalked(true);
  }, [phase]);
  useEffect(() => {
    if (p.sheet === 'chat') chatRef.current?.scrollTo({ top: chatRef.current.scrollHeight });
  }, [p.sheet, log]);

  const last = log[log.length - 1];
  const reply = [...log].reverse().find((l) => l.role === 'jarvis' && l.text)?.text ?? '';
  const asked = [...log].reverse().find((l) => l.role === 'user')?.text ?? '';
  const waiting = phase === 'thinking' && !(last?.role === 'jarvis' && last.text);
  const head = p.heard || (waiting ? asked : talked && reply ? reply : p.vision ? '' : greeting(p.callMe));
  const size = head.length < 70 ? 'l' : head.length < 190 ? 'm' : 's';
  const state = {
    idle: 'Tap the core to talk',
    listening: 'Listening',
    thinking: p.local ? 'Thinking on this phone. The first answer takes the longest.' : 'Thinking',
    speaking: 'Speaking',
  }[phase];
  const busy = phase === 'thinking' || phase === 'speaking';
  const typed = !!p.draft.trim();
  const note = last?.role === 'system' ? last.text : p.waking ? 'The humanoid is loading. It needs the internet for that.' : '';

  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!typed) return;
    p.onAsk(p.draft.trim());
    p.onDraft('');
    (document.activeElement as HTMLElement | null)?.blur();
  };

  return (
    <div className="jarvis-phone">
      <style>{CSS}</style>
      <div className="jarvis-aura" aria-hidden />

      <header className="jarvis-top">
        <div className="jarvis-id">
          <b>JARVIS</b>
          <span className={p.linked ? 'on' : ''}>{p.linked ? 'Linked to your PC' : 'Standalone'}</span>
        </div>
        <button className="jarvis-ico" onClick={p.onLook} aria-label={p.look === 'orb' ? 'Show the humanoid' : 'Show the orb'}>
          {p.look === 'orb' ? <PersonStanding size={22} /> : <Orbit size={22} />}
        </button>
        <button className="jarvis-ico" onClick={() => p.onSheet('chat')} aria-label="Chat and activity">
          <MessageSquareText size={22} />
        </button>
        <button className={`jarvis-ico ${p.update ? 'jarvis-dot' : ''}`} onClick={p.onSettings} aria-label={p.update ? 'Settings, an update is ready' : 'Settings'}>
          <Settings2 size={22} />
        </button>
      </header>

      <button className="jarvis-core" onClick={p.onCore} aria-label={phase === 'idle' ? 'Start talking' : phase === 'listening' ? 'Stop listening' : 'Interrupt'}>
        <svg viewBox="0 0 400 400" aria-hidden>
          <circle cx="200" cy="200" r="190" strokeWidth="6" strokeDasharray="1 8.95" />
          <circle cx="200" cy="200" r="176" strokeWidth="1.5" strokeDasharray="120 1000" className="arc" />
        </svg>
        {p.orb}
      </button>

      {(head || note) && (
        <section className="jarvis-say" aria-live="polite">
          <p className="jarvis-state">{state}</p>
          {head && <p className={`jarvis-head jarvis-${size} ${waiting ? 'jarvis-wait' : ''}`}>{head}</p>}
          {note && <p className="jarvis-note" role="status">{note}</p>}
        </section>
      )}

      {!talked && !p.vision && (
        <div className="jarvis-ideas">
          <button onClick={p.onVision}><Camera size={16} aria-hidden /> Ask about what you see</button>
          <button onClick={p.onPilot}><Crosshair size={16} aria-hidden /> Pilot: I use your phone for you</button>
          <button onClick={() => (p.onDraft('Let me teach you to '), document.getElementById('jarvis-input')?.focus())}><GraduationCap size={16} aria-hidden /> Teach me a task</button>
          {IDEAS.map((i) => <button key={i} onClick={() => p.onAsk(i)}>{i}</button>)}
        </div>
      )}

      <form className={`jarvis-dock jarvis-dock-${phase}`} onSubmit={submit}>
        <button type="button" className={`jarvis-ico ${p.vision ? 'on' : ''}`} onClick={p.onVision} aria-pressed={p.vision} aria-label={p.vision ? 'Close the camera' : 'Open the camera'}>
          <Camera size={22} />
        </button>
        <button type="button" className={`jarvis-ico ${p.pilot ? 'on' : ''}`} onClick={p.onPilot} aria-pressed={p.pilot} aria-label={p.pilot ? 'Switch Pilot off' : 'Switch Pilot on'}>
          <Crosshair size={22} />
        </button>
        <label className="sr-only" htmlFor="jarvis-input">Message JARVIS</label>
        <input id="jarvis-input" value={p.draft} onChange={(e) => p.onDraft(e.target.value)} placeholder={p.pilot ? 'What should I do?' : p.vision ? 'Ask about this' : 'Ask JARVIS'} autoComplete="off" enterKeyHint="send" />
        {typed ? (
          <button type="submit" className="jarvis-go" aria-label="Send"><ArrowUp size={24} /></button>
        ) : (
          <button type="button" className="jarvis-go" onClick={p.onCore} aria-label={busy ? 'Stop' : phase === 'listening' ? 'Stop listening' : 'Talk'}>
            {busy ? <Square size={18} fill="currentColor" /> : phase === 'listening' ? <span className="jarvis-bars" aria-hidden><i /><i /><i /><i /></span> : <Mic size={24} />}
          </button>
        )}
      </form>

      {p.sheet && (
        <div className="jarvis-scrim" onClick={() => p.onSheet(null)}>
          <section className="jarvis-sheet" role="dialog" aria-label="Chat and activity" onClick={(e) => e.stopPropagation()}>
            <header>
              <div className="jarvis-tabs" role="tablist">
                {(['chat', 'activity', 'pc'] as const).map((t) => (
                  <button key={t} role="tab" aria-selected={p.sheet === t} onClick={() => p.onSheet(t)}>
                    {{ chat: 'Chat', activity: 'Activity', pc: 'My PC' }[t]}
                  </button>
                ))}
              </div>
              <button className="jarvis-ico" onClick={() => p.onSheet(null)} aria-label="Close"><X size={22} /></button>
            </header>
            <div className="jarvis-body" ref={chatRef} role="tabpanel">
              {p.sheet === 'chat' && (
                log.length ? (
                  log.map((l, i) => <p key={i} className={`jarvis-msg jarvis-${l.role}`}>{l.text || '···'}</p>)
                ) : (
                  <p className="jarvis-empty">Your chats with JARVIS show up here.</p>
                )
              )}
              {p.sheet === 'activity' && p.activity}
              {p.sheet === 'pc' && p.pc}
            </div>
          </section>
        </div>
      )}

      {p.pilotCard && (
        <div className="jarvis-scrim" onClick={() => p.onPilotCard('close')}>
          <section className="jarvis-sheet jarvis-pilot" role="dialog" aria-label="Pilot" onClick={(e) => e.stopPropagation()}>
            <header>
              <h2>Pilot is a premium feature. You get it free.</h2>
              <button className="jarvis-ico" onClick={() => p.onPilotCard('close')} aria-label="Close"><X size={22} /></button>
            </header>
            <p>One person builds this. If it helps you, please give something back: a star costs nothing, a chai is ₹50, a coffee ₹200.</p>
            <div className="jarvis-give">
              <button onClick={() => void window.open('https://github.com/IshaanDhore/JARVIS-AI', '_blank')}>⭐ Give a star</button>
              <button onClick={() => p.onPilotCard('coffee')}>☕ Chai or coffee</button>
            </div>
            {p.pilotCard === 'old' ? (
              <p>Pilot needs Android 11 or newer.</p>
            ) : p.pilotCard === 'off' ? (
              <>
                <p>First, allow it once: in Android's Accessibility settings, open <b>JARVIS Pilot</b> and switch it on. Then come back here.</p>
                <p className="jarvis-fine">Already on, or does Android say it's malfunctioning? Switch it off and on again.</p>
                <p className="jarvis-fine">Is it greyed out? Open JARVIS's App info in Android settings, tap the three dots, then "Allow restricted settings".</p>
                <button className="jarvis-start" onClick={() => void window.open('android.settings.ACCESSIBILITY_SETTINGS')}>Open Android settings</button>
              </>
            ) : (
              <>
                <p className="jarvis-fine">Pilot sends the words on your screen to the AI you chose. It asks before it sends, buys or deletes, never types passwords, and stays out of banking apps. Stop it with STOP.</p>
                <button className="jarvis-start" onClick={() => p.onPilotCard('start')}>Start Pilot</button>
              </>
            )}
          </section>
        </div>
      )}
    </div>
  );
}

const CSS = `
.jarvis-phone{--text:#DCEEFF;--muted:#8FA6B8;--glass:rgba(30,144,255,0.08);--edge:rgba(30,144,255,0.13);--warm:#F5C242;--spring:cubic-bezier(.2,.9,.25,1.15);
  background:#040A14;font-family:var(--jarvis-font-display),Roboto,system-ui,sans-serif;-webkit-tap-highlight-color:transparent}
.jarvis-phone *{font-family:inherit}
.jarvis-phone button:active{opacity:.65}
.jarvis-phone .jarvis-grid{display:none}
.jarvis-phone{position:absolute!important;inset:0;z-index:1;display:flex;flex-direction:column;
  padding:max(env(safe-area-inset-top),36px) 0 max(env(safe-area-inset-bottom),20px)}
.jarvis-phone>*{position:relative}
.jarvis-aura{position:absolute!important;inset:0;z-index:-1;pointer-events:none;overflow:hidden;transition:opacity .8s;opacity:.55}
.jarvis-aura::before,.jarvis-aura::after{content:"";position:absolute;width:130vw;height:62vh;left:-15vw;bottom:-34vh;border-radius:50%;will-change:transform;
  background:radial-gradient(closest-side,color-mix(in srgb,var(--jarvis-accent) 62%,transparent),transparent);animation:jarvis-drift 13s ease-in-out infinite alternate}
.jarvis-aura::after{width:90vw;height:44vh;left:35vw;bottom:-26vh;background:radial-gradient(closest-side,color-mix(in srgb,var(--jarvis-glow) 42%,transparent),transparent);animation:jarvis-drift 9s ease-in-out infinite alternate-reverse}
.jarvis-listening .jarvis-aura,.jarvis-speaking .jarvis-aura{opacity:1}
.jarvis-thinking .jarvis-aura{opacity:.85}
.jarvis-thinking .jarvis-aura::before,.jarvis-thinking .jarvis-aura::after{animation-duration:2.4s}
@keyframes jarvis-drift{from{transform:translate3d(-7%,4%,0) scale(1)}to{transform:translate3d(9%,-7%,0) scale(1.12)}}
.jarvis-top{display:flex;align-items:center;gap:8px;padding:8px 12px 8px 22px}
.jarvis-id{flex:1;min-width:0}
.jarvis-id b{display:block;font-weight:500;font-size:15px;letter-spacing:.26em}
.jarvis-id span{display:flex;align-items:center;gap:7px;margin-top:3px;font-size:13px;color:var(--muted)}
.jarvis-id span::before{content:"";width:7px;height:7px;border-radius:50%;border:1.5px solid var(--muted)}
.jarvis-id span.on::before{border-color:#5CC8FF;background:#5CC8FF}
.jarvis-ico{flex:none;display:grid;place-items:center;width:48px;height:48px;padding:0;border:0;border-radius:50%;background:none;color:var(--jarvis-text);transition:background .2s,opacity .12s}
.jarvis-ico.on{background:var(--jarvis-text);color:#040A14}
.jarvis-dot{position:relative}.jarvis-dot::after{content:"";position:absolute;top:10px;right:10px;width:9px;height:9px;border-radius:50%;background:color-mix(in srgb,var(--jarvis-accent) 60%,var(--jarvis-glow));box-shadow:0 0 0 2px #040A14}
.jarvis-core{align-self:center;flex:0 1 auto;display:block;width:min(100vw,50dvh);aspect-ratio:1;min-height:0;margin:auto 0 0;padding:0;border:0;background:none;border-radius:50%}
.jarvis-core svg{pointer-events:none;position:absolute;inset:3%;width:94%;height:94%;fill:none;stroke:var(--jarvis-accent);opacity:.34;animation:jarvis-rot 90s linear infinite;transition:opacity .5s}
.jarvis-core svg .arc{opacity:0;transition:opacity .4s;transform-origin:center;stroke:var(--jarvis-glow);stroke-linecap:round}
.jarvis-thinking .jarvis-core svg{opacity:.8}
.jarvis-thinking .jarvis-core svg .arc{opacity:1;animation:jarvis-rot 1.3s linear infinite}
.jarvis-say{flex:0 1 auto;min-height:0;display:flex;flex-direction:column;align-items:center;padding:4px 26px 18px;margin-bottom:auto;text-align:center}
.jarvis-state{margin:0 0 10px;font-size:14px;color:var(--jarvis-text-tertiary)}
.jarvis-listening .jarvis-state,.jarvis-speaking .jarvis-state{color:color-mix(in srgb,var(--jarvis-accent) 45%,#fff)}
.jarvis-head{margin:0;max-width:34ch;min-height:0;overflow-y:auto;overflow-wrap:anywhere;text-wrap:balance;font-weight:300;letter-spacing:-.02em;color:var(--jarvis-text);scrollbar-width:none;animation:jarvis-up .5s var(--spring)}
.jarvis-l{font-size:33px;line-height:1.16}.jarvis-m{font-size:23px;line-height:1.32;letter-spacing:-.01em}.jarvis-s{max-height:30dvh;font-size:18px;line-height:1.45;font-weight:400;letter-spacing:0;text-wrap:pretty}
.jarvis-wait{background:linear-gradient(100deg,rgba(220,238,255,.62) 35%,#fff 50%,rgba(220,238,255,.62) 65%) 0/260% 100%;-webkit-background-clip:text;background-clip:text;color:transparent;animation:jarvis-shine 1.7s linear infinite}
@keyframes jarvis-shine{from{background-position:130% 0}to{background-position:-30% 0}}
@keyframes jarvis-up{from{opacity:0;transform:translateY(14px)}}
.jarvis-note{margin:14px 0 0;padding:10px 16px;border-radius:16px;background:rgba(30,144,255,0.08);font-size:14px;line-height:1.45;color:var(--jarvis-text)}
.jarvis-ideas{flex:none;display:flex;gap:8px;overflow-x:auto;padding:0 16px 14px;scrollbar-width:none;scroll-snap-type:x proximity;scroll-padding:16px}
.jarvis-ideas button{flex:none;display:inline-flex;align-items:center;gap:8px;height:48px;padding:0 18px;border:1px solid var(--edge);border-radius:24px;background:rgba(30,144,255,0.08);color:var(--jarvis-text);font:400 15px var(--jarvis-font-display),sans-serif;scroll-snap-align:start}
.jarvis-dock{flex:none;display:flex;align-items:center;gap:4px;margin:0 14px 6px;padding:7px;border-radius:36px;background:rgba(30,144,255,0.08);backdrop-filter:blur(22px) saturate(1.5);box-shadow:inset 0 1px 0 rgba(255,255,255,.16),inset 0 0 0 1px var(--edge),0 12px 40px rgba(0,0,0,.5)}
.jarvis-dock::before{content:"";position:absolute;inset:-14px 6%;z-index:-1;border-radius:50px;background:linear-gradient(90deg,var(--jarvis-accent),var(--jarvis-glow),var(--jarvis-accent)) 0/200% 100%;filter:blur(24px);opacity:.16;transition:opacity .5s;animation:jarvis-flow 5s linear infinite}
.jarvis-dock-listening::before,.jarvis-dock-speaking::before{opacity:.45}
.jarvis-dock-thinking::before{opacity:.5;animation-duration:1.4s}
@keyframes jarvis-flow{to{background-position:200% 0}}
.jarvis-dock input{flex:1;min-width:0;height:56px;padding:0 6px;border:0;background:none;color:var(--jarvis-text);font:400 17px var(--jarvis-font-display),sans-serif}
.jarvis-dock input:focus-visible{outline:none!important}
.jarvis-dock:focus-within{box-shadow:inset 0 0 0 1.5px color-mix(in srgb,var(--jarvis-accent) 70%,#fff),0 12px 40px rgba(0,0,0,.5)}
.jarvis-dock input::placeholder{color:var(--jarvis-text-tertiary);opacity:1}
.jarvis-go{flex:none;display:grid;place-items:center;width:56px;height:56px;padding:0;border:0;border-radius:50%;color:#fff;background:linear-gradient(150deg,color-mix(in srgb,var(--jarvis-accent) 78%,var(--jarvis-glow)),color-mix(in srgb,var(--jarvis-accent) 72%,#000));box-shadow:inset 0 1px 1px rgba(255,255,255,.4);transition:border-radius .35s var(--spring)}
.jarvis-dock-thinking .jarvis-go,.jarvis-dock-speaking .jarvis-go{border-radius:19px}
.jarvis-bars{display:flex;align-items:center;gap:4px;height:24px}
.jarvis-bars i{width:4px;height:100%;border-radius:2px;background:#fff;transform:scaleY(.3);animation:jarvis-bar .8s ease-in-out infinite alternate}
.jarvis-bars i:nth-child(2){animation-delay:-.5s}.jarvis-bars i:nth-child(3){animation-delay:-.2s}.jarvis-bars i:nth-child(4){animation-delay:-.7s}
@keyframes jarvis-bar{to{transform:scaleY(1)}}
.jarvis-scrim{position:absolute!important;inset:0;z-index:5;display:flex;align-items:flex-end;background:rgba(0,0,0,.6);animation:jarvis-fade .2s}
.jarvis-sheet{display:flex;flex-direction:column;width:100%;height:78dvh;border-radius:32px 32px 0 0;background:#0A1426;box-shadow:inset 0 1px 0 rgba(255,255,255,.14);animation:jarvis-rise .42s cubic-bezier(.2,.9,.25,1)}
@keyframes jarvis-rise{from{transform:translateY(100%)}}
.jarvis-sheet>header{display:flex;align-items:center;justify-content:space-between;padding:14px 12px 10px 16px}
.jarvis-tabs{display:flex;padding:4px;border-radius:28px;background:rgba(255,255,255,.07)}
.jarvis-tabs button{min-height:48px;padding:0 17px;border:0;border-radius:24px;background:none;color:var(--jarvis-text-tertiary);font:500 15px var(--jarvis-font-display),sans-serif;transition:background .25s,color .25s}
.jarvis-tabs button[aria-selected=true],.jarvis-tabs button[aria-pressed=true]{background:var(--jarvis-text);color:#040A14}
.jarvis-body{flex:1;min-height:0;overflow-y:auto;overscroll-behavior:contain;display:flex;flex-direction:column;gap:10px;padding:8px 18px max(env(safe-area-inset-bottom),24px)}
.jarvis-msg{flex:none;margin:0;max-width:86%;font-size:16px;line-height:1.5;overflow-wrap:anywhere}
.jarvis-msg.jarvis-user{align-self:flex-end;padding:11px 16px;border-radius:22px 22px 6px 22px;background:color-mix(in srgb,var(--jarvis-accent) 34%,#040A14)}
.jarvis-msg.jarvis-jarvis{align-self:flex-start;padding:4px 0}
.jarvis-msg.jarvis-system{align-self:center;text-align:center;font-size:14px;color:var(--jarvis-text-tertiary)}
.jarvis-pilot{height:auto;max-height:86dvh;overflow-y:auto;gap:14px;padding-bottom:max(env(safe-area-inset-bottom),24px)}
.jarvis-pilot h2{margin:0;font:500 21px/1.3 var(--jarvis-font-display),sans-serif}
.jarvis-pilot p{margin:0;padding:0 16px;font-size:16px;line-height:1.5}.jarvis-pilot .jarvis-fine{font-size:14px;color:var(--jarvis-text-tertiary)}
.jarvis-give{display:flex;gap:8px;padding:0 16px}
.jarvis-give button{flex:1;height:48px;border:1px solid var(--edge);border-radius:24px;background:rgba(30,144,255,0.08);color:var(--jarvis-text);font:500 15px var(--jarvis-font-display),sans-serif}
.jarvis-start{flex:none;height:54px;margin:0 16px;border:0;border-radius:27px;background:var(--jarvis-text);color:#040A14;font:600 17px var(--jarvis-font-display),sans-serif}
.jarvis-empty{margin:auto;max-width:28ch;text-align:center;font-size:16px;line-height:1.5;color:var(--jarvis-text-tertiary)}
.jarvis-seeing .jarvis-core,.jarvis-seeing .jarvis-aura,.jarvis-seeing .jarvis-top{display:none}
.jarvis-seeing{pointer-events:none;justify-content:flex-end}.jarvis-seeing>*{pointer-events:auto}
.jarvis-seeing .jarvis-say{margin:0 14px 78px;padding:16px 20px;border-radius:26px;background:rgba(10,20,38,0.78);text-align:left;align-items:flex-start}
.jarvis-seeing .jarvis-head{max-width:none;font-size:18px;line-height:1.42;font-weight:400;letter-spacing:0;max-height:30dvh;text-wrap:pretty}
.jarvis-seeing .jarvis-note{margin:0;padding:0;background:none}
@media (max-height:640px){.jarvis-ideas{display:none}.jarvis-l{font-size:24px}}
@media (orientation:landscape) and (max-height:520px){.jarvis-core{width:min(38vw,42dvh)}.jarvis-ideas{display:none}.jarvis-l{font-size:24px}}
@media (prefers-reduced-motion:reduce){.jarvis-phone *,.jarvis-phone *::before,.jarvis-phone *::after{animation:none!important}.jarvis-wait{background:none;color:var(--jarvis-text)}}
`;
