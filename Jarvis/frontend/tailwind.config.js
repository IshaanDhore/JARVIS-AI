/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        bg: '#05090d',
        panel: '#0a0f14',
        border: '#1fbfa3',
        accent: '#3fd8f0',
        amber: '#f5c242',
        red: '#ff4d4d',
        slate: {
          400: '#8fa6b8',
          500: '#64748b',
          600: '#475569',
          800: '#1e293b',
        },
      },
      fontFamily: {
        mono: ['"SFMono-Regular"', 'Consolas', '"Liberation Mono"', 'monospace'],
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
