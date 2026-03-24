/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        hering: {
          red: '#C8102E',
          dark: '#1A1A1A',
          light: '#F5F5F5',
        },
      },
    },
  },
  plugins: [],
}
