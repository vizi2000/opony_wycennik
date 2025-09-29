/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        brand: {
          primary: '#1b75bc',
          secondary: '#ffb400'
        }
      }
    }
  },
  plugins: []
};
