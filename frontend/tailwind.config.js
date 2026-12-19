/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
        display: ['"Space Grotesk"', 'Inter', 'system-ui', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'monospace'],
      },
      colors: {
        canvas: '#F4F7FC',
        surface: '#FFFFFF',
        ink: '#0F172A',
        royal: '#2563EB',
        indigoAccent: '#6366F1',
        violetAccent: '#7C3AED',
        tealAccent: '#0D9488',
        coralAccent: '#F97316',
        emeraldAccent: '#10B981',
      },
      boxShadow: {
        card: '0 1px 3px rgba(15, 23, 42, 0.04), 0 8px 24px -4px rgba(15, 23, 42, 0.06)',
        cardHover: '0 8px 28px -4px rgba(37, 99, 235, 0.12), 0 2px 8px rgba(15, 23, 42, 0.04)',
        elevated: '0 14px 36px -8px rgba(15, 23, 42, 0.10)',
        glowBlue: '0 8px 24px -4px rgba(37, 99, 235, 0.28)',
      },
    },
  },
  plugins: [],
}
