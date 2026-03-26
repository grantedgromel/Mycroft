/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        mycroft: {
          bg: '#0a0a0f',
          surface: '#12121a',
          border: '#1e1e2e',
          accent: '#3b82f6',
          'accent-dim': '#1e3a5f',
          text: '#e2e2e8',
          muted: '#6b6b80',
          success: '#22c55e',
          warning: '#eab308',
          danger: '#ef4444',
          'surface-hover': '#1a1a28',
        },
      },
      fontFamily: {
        mono: ['"JetBrains Mono"', '"SF Mono"', '"Fira Code"', 'monospace'],
        display: ['"Inter"', '"Helvetica Neue"', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
