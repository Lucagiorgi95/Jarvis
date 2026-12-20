const props = {
  width: 20,
  height: 20,
  viewBox: '0 0 24 24',
  fill: 'none',
  stroke: 'currentColor',
  strokeWidth: 1.8,
  strokeLinecap: 'round',
  strokeLinejoin: 'round',
  'aria-hidden': true,
} as const

export const MicIcon = () => (
  <svg {...props}>
    <rect x="9" y="3" width="6" height="11" rx="3" />
    <path d="M5.500 11.500a6.500 6.500 0 0 0 13 0M12 18v3" />
  </svg>
)

export const MicOffIcon = () => (
  <svg {...props}>
    <rect x="9" y="3" width="6" height="11" rx="3" />
    <path d="M5.500 11.500a6.500 6.500 0 0 0 13 0M12 18v3M4 4l16 16" />
  </svg>
)

export const SendIcon = () => (
  <svg {...props}>
    <path d="M12 19V5M6 11l6-6 6 6" />
  </svg>
)

export const StopIcon = () => (
  <svg {...props}>
    <rect x="7" y="7" width="10" height="10" rx="1.500" fill="currentColor" stroke="none" />
  </svg>
)
