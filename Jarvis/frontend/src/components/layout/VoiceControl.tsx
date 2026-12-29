import React, { useEffect, useState } from 'react';

interface VoiceControlProps {
  onTextResult: (text: string) => void;
}

export const VoiceControl: React.FC<VoiceControlProps> = ({ onTextResult }) => {
  const [isListening, setIsListening] = useState(false);
  const [voiceStatus, setVoiceStatus] = useState<{
    stt_available: boolean;
    tts_edge_available: boolean;
    tts_sapi_available: boolean;
    wakeword_available: boolean;
    local_only: boolean;
  } | null>(null);
  const [mediaRecorder, setMediaRecorder] = useState<MediaRecorder | null>(null);

  // Fetch voice status on mount
  useEffect(() => {
    fetch('/voice/status')
      .then((r) => r.json())
      .then((data) => setVoiceStatus(data))
      .catch((err) => console.error('Voice status failed:', err));
  }, []);

  const startListening = async () => {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      alert('Microphone not available');
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const recorder = new MediaRecorder(stream, { mimeType: 'audio/webm;codecs=opus' });
      const chunks: Blob[] = [];

      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunks.push(e.data);
      };

      recorder.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        const audioBlob = new Blob(chunks, { type: 'audio/webm' });

        // Send to STT endpoint
        const formData = new FormData();
        formData.append('audio', audioBlob, 'recording.webm');

        try {
          const res = await fetch('/voice/stt', {
            method: 'POST',
            body: formData,
          });
          const data = await res.json();
          if (data.text) {
            onTextResult(data.text);
          }
        } catch (err) {
          console.error('STT failed:', err);
        }
      };

      setMediaRecorder(recorder);
      recorder.start(1000);
      setIsListening(true);
    } catch (err) {
      console.error('Microphone access failed:', err);
      alert('Microphone access denied');
    }
  };

  const stopListening = () => {
    if (mediaRecorder && isListening) {
      mediaRecorder.stop();
      setIsListening(false);
    }
  };

  if (!voiceStatus) {
    return (
      <div className="text-xs text-slate-500">Loading voice...</div>
    );
  }

  return (
    <div className="flex items-center gap-2">
      {/* Voice status indicators */}
      <div className="flex items-center gap-1">
        <span className={`w-2 h-2 rounded-full ${voiceStatus.stt_available ? 'bg-accent' : 'bg-slate-600'}`} title="STT" />
        <span className={`w-2 h-2 rounded-full ${voiceStatus.tts_edge_available || voiceStatus.tts_sapi_available ? 'bg-accent' : 'bg-slate-600'}`} title="TTS" />
      </div>

      {/* Push-to-talk button */}
      <button
        onClick={() => {
          if (isListening) {
            stopListening();
          } else {
            startListening();
          }
        }}
        className={`px-3 py-1.5 rounded text-xs uppercase tracking-wider border transition ${
          isListening
            ? 'bg-red-500 text-white border-red-500'
            : 'bg-transparent text-accent border-accent/50 hover:bg-accent/10'
        }`}
      >
        {isListening ? '■ Listening' : '▶ Push-to-Talk'}
      </button>

      {/* Local-only mode indicator */}
      <span className={`text-[10px] uppercase tracking-wider border px-2 py-0.5 rounded ${
        voiceStatus.local_only
          ? 'bg-amber-900/30 text-amber-300 border-amber-500/50'
          : 'bg-slate-800/30 text-slate-400 border-slate-600/50'
      }`}>
        {voiceStatus.local_only ? 'LOCAL ONLY' : 'CLOUD OK'}
      </span>
    </div>
  );
};
