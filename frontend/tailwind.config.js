/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        obsidian: {
          950: '#090909',
          900: '#111111',
          850: '#141414',
          800: '#181818',
          750: '#202020',
          700: '#292929',
        },
        crimson: {
          600: '#E11D48',
          500: '#F43F5E',
          700: '#BE123C',
          900: '#4C0519',
        },
        ink: {
          primary: '#F8FAFC',
          secondary: '#A1A1AA',
          muted: '#71717A',
        },
        status: {
          success: '#22C55E',
          warning: '#F59E0B',
          critical: '#EF4444',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'Consolas', 'monospace'],
      },
      boxShadow: {
        enterprise: '0 1px 2px 0 rgba(0, 0, 0, 0.6), 0 0 0 1px rgba(41, 41, 41, 0.8)',
        crimsonGlow: '0 0 0 1px rgba(225, 29, 72, 0.5), 0 8px 24px -12px rgba(225, 29, 72, 0.35)',
      },
    },
  },
  plugins: [],
};
