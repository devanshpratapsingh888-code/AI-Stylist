/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        canvas: '#FAF8F4',
        surface: '#FFFFFF',
        'surface-muted': '#F3EFE7',
        ink: {
          DEFAULT: '#15201B',
          muted: '#5C665F',
        },
        primary: {
          DEFAULT: '#17392B',
          hover: '#10291F',
          soft: '#EEF4F0',
        },
        accent: {
          DEFAULT: '#8FB89B',
          border: '#C5DBC9',
        },
        border: {
          DEFAULT: '#E7E2D8',
          strong: '#D5CEC0',
        },
        danger: {
          DEFAULT: '#A83232',
          hover: '#8C2626',
          soft: '#FDF4F4',
          border: '#ECCACA',
        },
        // Keep legacy palette aliases mapped to the new design system so existing routes stay consistent during migration
        cream: {
          50: '#FFFFFF',
          100: '#FAF8F4',
          200: '#F3EFE7',
          300: '#E7E2D8',
          400: '#D5CEC0',
          500: '#9A9488',
        },
        forest: {
          50: '#EEF4F0',
          100: '#DCE9E0',
          200: '#C5DBC9',
          300: '#8FB89B',
          400: '#5D8F6E',
          500: '#2E5D46',
          600: '#1F4937',
          700: '#17392B',
          800: '#17392B',
          900: '#15201B',
          950: '#10291F',
        },
        sage: {
          300: '#8FB89B',
          400: '#8FB89B',
          500: '#5D8F6E',
        },
      },
      fontFamily: {
        sans: ['"DM Sans"', 'ui-sans-serif', 'system-ui', '-apple-system', 'sans-serif'],
        serif: ['"Cormorant Garamond"', 'ui-serif', 'Georgia', 'serif'],
      },
      fontSize: {
        xs: ['12px', { lineHeight: '16px' }],
        sm: ['14px', { lineHeight: '20px' }],
        base: ['16px', { lineHeight: '24px' }],
        lg: ['20px', { lineHeight: '28px' }],
        xl: ['20px', { lineHeight: '28px' }],
        '2xl': ['28px', { lineHeight: '34px' }],
        '3xl': ['40px', { lineHeight: '46px' }],
        '4xl': ['40px', { lineHeight: '46px' }],
      },
      borderRadius: {
        control: '8px',
        card: '14px',
      },
      boxShadow: {
        card: '0 1px 2px rgba(21, 32, 27, 0.04)',
        dialog: '0 12px 32px rgba(21, 32, 27, 0.12)',
        subtle: '0 1px 2px rgba(21, 32, 27, 0.04)',
        elevated: '0 2px 8px rgba(21, 32, 27, 0.06)',
        'elevated-lg': '0 12px 32px rgba(21, 32, 27, 0.12)',
      },
    },
  },
  plugins: [],
};
