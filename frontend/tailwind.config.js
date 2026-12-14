/** @type {import('tailwindcss').Config} */
export default {
  darkMode: ['class'],
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'monospace'],
      },
      colors: {
        navy: {
          950: '#050B18',
          900: '#0A1226',
          800: '#0F1B35',
          700: '#162447',
        },
        cyber: {
          blue: '#3B82F6',
          cyan: '#06B6D4',
          emerald: '#10B981',
          amber: '#F59E0B',
          rose: '#F43F5E',
        },
      },
      boxShadow: {
        cyber: '0 0 24px -4px rgba(6, 182, 212, 0.25)',
        card: '0 10px 30px -10px rgba(2, 6, 23, 0.7)',
      },
    },
  },
  plugins: [require('tailwindcss-animate')],
}
