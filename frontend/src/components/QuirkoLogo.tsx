export function QuirkoLogo({ size = 36 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 40 40"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
    >
      <rect width="40" height="40" rx="12" fill="#FFB45D" />
      <circle cx="19" cy="19" r="9.5" stroke="#17182B" strokeWidth="4" />
      <path
        d="M23.5 23.5L30.5 30.5"
        stroke="#17182B"
        strokeWidth="4"
        strokeLinecap="round"
      />
      <path
        d="M31.5 9.5L32.4 11.9L34.8 12.8L32.4 13.7L31.5 16.1L30.6 13.7L28.2 12.8L30.6 11.9L31.5 9.5Z"
        fill="#17182B"
      />
    </svg>
  );
}
