/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // JARVIS blue theme (Open Ultron inspired)
        'jarvis-bg': '#040A14',
        'jarvis-panel': '#0A1426',
        'jarvis-border': '#12406E',
        'jarvis-accent': '#1E90FF',
        'jarvis-accent-hover': '#3FA7FF',
        'jarvis-glow': '#5CC8FF',
        'jarvis-amber': '#F5C242',
        'jarvis-amber-hover': '#E9B94C',
        'jarvis-red': '#FF4D4D',
        'jarvis-text': '#DCEEFF',
        'jarvis-text-secondary': '#8FA6B8',
        'jarvis-text-tertiary': '#4E6E8A',
        'jarvis-text-inverse': '#040A14',
        'jarvis-success': '#22C55E',
        'jarvis-warning': '#F59E0B',
        'jarvis-error': '#FF4D4D',
      },
      fontFamily: {
        mono: ['"SFMono-Regular"', 'Consolas', '"Liberation Mono"', 'monospace'],
        'jarvis-mono': ['"SFMono-Regular"', 'Consolas', '"Liberation Mono"', 'ui-monospace', 'monospace'],
        heading: ['"Segoe UI Variable"', '-apple-system', 'BlinkMacSystemFont', '"Segoe UI"', 'sans-serif'],
      },
      animation: {
        'rotateIdle': 'rotateIdle 12s linear infinite',
        'rotateThink': 'rotateThink 9s linear infinite',
        'rotateSpeak': 'rotateSpeak 6s linear infinite',
        'pulse': 'pulse 2s ease-in-out infinite',
      },
      keyframes: {
        rotateIdle: {
          '0%': { transform: 'rotate(0deg)' },
          '100%': { transform: 'rotate(360deg)' },
        },
        rotateThink: {
          '0%': { transform: 'rotate(0deg)' },
          '100%': { transform: 'rotate(360deg)' },
        },
        rotateSpeak: {
          '0%': { transform: 'rotate(0deg)' },
          '100%': { transform: 'rotate(360deg)' },
        },
        pulse: {
          '0%, 100%': { opacity: '1', r: '22' },
          '50%': { opacity: '0.6', r: '26' },
        },
      },
    },
  },
  plugins: [],
}
