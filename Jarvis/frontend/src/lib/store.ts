import { create } from 'zustand';

type RingState = 'idle' | 'listening' | 'thinking' | 'speaking';

interface StreamState {
  isStreaming: boolean;
  conversationId: string | null;
  content: string;
  phase: RingState;
}

interface AppSettings {
  voiceOutputEnabled: boolean;
  voiceAutoplay: boolean;
}

interface AppStore {
  sidebarOpen: boolean;
  setSidebarOpen: (open: boolean) => void;
  streamState: StreamState;
  setStreamState: (state: Partial<StreamState>) => void;
  settings: AppSettings;
  setSettings: (settings: Partial<AppSettings>) => void;
}

export const useAppStore = create<AppStore>((set) => ({
  sidebarOpen: false,
  setSidebarOpen: (open: boolean) => set({ sidebarOpen: open }),
  streamState: {
    isStreaming: false,
    conversationId: null,
    content: '',
    phase: 'idle',
  },
  setStreamState: (state: Partial<StreamState>) =>
    set((prev) => ({ streamState: { ...prev.streamState, ...state } })),
  settings: {
    voiceOutputEnabled: false,
    voiceAutoplay: false,
  },
  setSettings: (settings: Partial<AppSettings>) =>
    set((prev) => ({ settings: { ...prev.settings, ...settings } })),
}));
