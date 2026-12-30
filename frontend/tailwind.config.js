/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          bg: '#F7F8F6',
          sidebar: '#EEF1EC',
          surface: '#FFFFFF',
          text: {
            primary: '#202522',
            secondary: '#68716B',
          },
          accent: {
            DEFAULT: '#315C4A',
            hover: '#264A3B',
            light: '#E2ECE6',
          },
          border: '#E1E5E0',
          hover: '#E7EBE4',
        }
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
      },
      boxShadow: {
        subtle: '0 1px 3px 0 rgba(32, 37, 34, 0.05), 0 1px 2px 0 rgba(32, 37, 34, 0.03)',
        card: '0 4px 6px -1px rgba(32, 37, 34, 0.05), 0 2px 4px -1px rgba(32, 37, 34, 0.03)',
      },
      borderRadius: {
        'default': '8px',
      }
    },
  },
  plugins: [],
}
