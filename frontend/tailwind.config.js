/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        navy: {
          900: '#0B1324',
          800: '#0F172A',
          700: '#1E293B',
        },
      },
    },
  },
  plugins: [],
}
