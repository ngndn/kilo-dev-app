/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        bullish: '#16a34a',
        bearish: '#dc2626',
        neutral: '#ca8a04',
      },
    },
  },
  plugins: [],
}
