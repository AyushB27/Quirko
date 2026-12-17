import { useId } from "react";
import { motion } from "framer-motion";

export function ClayTrophyIllustration({ size = 64 }: { size?: number }) {
  const uid = useId().replace(/:/g, "");
  return (
    <motion.svg
      width={size}
      height={size}
      viewBox="0 0 88 88"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      whileHover={{ rotate: [-2, 3, 0], scale: 1.06 }}
      transition={{ duration: 0.35 }}
      aria-hidden="true"
    >
      <defs>
        <radialGradient id={`cup-${uid}`} cx="35%" cy="28%" r="72%">
          <stop offset="0%" stopColor="#FFD28A" />
          <stop offset="55%" stopColor="#FF974D" />
          <stop offset="100%" stopColor="#D96B27" />
        </radialGradient>
        <radialGradient id={`star-${uid}`} cx="35%" cy="30%" r="70%">
          <stop offset="0%" stopColor="#CBB7FF" />
          <stop offset="100%" stopColor="#8163EB" />
        </radialGradient>
      </defs>
      {/* Floating tactile lavender star */}
      <path
        d="M70 14L72.6 20.3L79.4 20.9L74.2 25.4L75.8 32L70 28.4L64.2 32L65.8 25.4L60.6 20.9L67.4 20.3L70 14Z"
        fill={`url(#star-${uid})`}
      />
      {/* Handles */}
      <path
        d="M25 28C16 28 14 39 22 44"
        stroke="#FFB45D"
        strokeWidth="5.5"
        strokeLinecap="round"
      />
      <path
        d="M55 28C64 28 66 39 58 44"
        stroke="#FFB45D"
        strokeWidth="5.5"
        strokeLinecap="round"
      />
      {/* Cup body */}
      <path
        d="M23 23H57V38C57 49 49 56 40 56C31 56 23 49 23 38V23Z"
        fill={`url(#cup-${uid})`}
      />
      {/* Rim */}
      <rect x="20" y="18" width="40" height="7.5" rx="3.75" fill="#FFD28A" />
      {/* Stem & base */}
      <rect x="36" y="54" width="8" height="11" rx="3" fill="#FFB45D" />
      <rect x="27" y="64" width="26" height="9" rx="4.5" fill={`url(#cup-${uid})`} />
      {/* Sparkle */}
      <path d="M16 14L17.4 17.6L21 19L17.4 20.4L16 24L14.6 20.4L11 19L14.6 17.6L16 14Z" fill="#70D6B2" />
    </motion.svg>
  );
}

export function ClayPuzzleIllustration({ size = 64 }: { size?: number }) {
  const uid = useId().replace(/:/g, "");
  return (
    <motion.svg
      width={size}
      height={size}
      viewBox="0 0 88 88"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      whileHover={{ scale: 1.06, rotate: 2 }}
      transition={{ type: "spring", stiffness: 280, damping: 16 }}
      aria-hidden="true"
    >
      <defs>
        <linearGradient id={`p1-${uid}`} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#FFC77D" />
          <stop offset="100%" stopColor="#F59B38" />
        </linearGradient>
        <linearGradient id={`p2-${uid}`} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#FFE485" />
          <stop offset="100%" stopColor="#F5C038" />
        </linearGradient>
        <linearGradient id={`p3-${uid}`} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#FF9E70" />
          <stop offset="100%" stopColor="#E6693B" />
        </linearGradient>
        <linearGradient id={`p4-${uid}`} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#B8A9FF" />
          <stop offset="100%" stopColor="#8163EB" />
        </linearGradient>
      </defs>
      <g transform="rotate(-6 44 44)">
        <rect x="18" y="18" width="24" height="24" rx="6" fill={`url(#p1-${uid})`} />
        <rect x="44" y="18" width="24" height="24" rx="6" fill={`url(#p2-${uid})`} />
        <rect x="18" y="44" width="24" height="24" rx="6" fill={`url(#p3-${uid})`} />
        <rect x="44" y="44" width="24" height="24" rx="6" fill={`url(#p4-${uid})`} />
        {/* Interlocking puzzle tabs */}
        <circle cx="43" cy="30" r="5" fill={`url(#p1-${uid})`} />
        <circle cx="56" cy="43" r="5" fill={`url(#p2-${uid})`} />
        <circle cx="30" cy="45" r="5" fill={`url(#p3-${uid})`} />
        <circle cx="45" cy="56" r="5" fill={`url(#p4-${uid})`} />
      </g>
    </motion.svg>
  );
}
