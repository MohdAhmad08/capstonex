/** @type {import('tailwindcss').Config} */
export default {
  darkMode: ['class'],
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        charcoal: '#2A2A2A',
        charcoalSecondary: '#333333',
        cardBg: '#383838',
        elevated: '#414141',
        borderLine: '#555555',
        silver: '#C0C0C0',
        primaryText: '#F5F5F5',
        accentRed: '#E10600',
        accentRedHover: '#FF2520',
        successGreen: '#3DBB78',
        warningAmber: '#F0B429',
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['JetBrains Mono', 'monospace'],
      },
    },
  },
  plugins: [],
};
