/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        ink: { DEFAULT: '#0E1B2C', 800: '#16273D', 700: '#1F3652', 500: '#5B6B80', 300: '#A9B4C2' },
        paper: { DEFAULT: '#F8F5EE', 200: '#EFEADD' },
        brass: { DEFAULT: '#B5832E', light: '#F0E2BF', dark: '#8A6320' },
        good: '#2F7D5B',
        bad: '#B54A3C',
        warn: '#C4881C',
      },
      fontFamily: {
        serif: ['Fraunces', 'Georgia', 'serif'],
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
      boxShadow: { card: '0 1px 2px rgba(14,27,44,.05), 0 8px 24px -12px rgba(14,27,44,.18)' },
    },
  },
  plugins: [],
}
