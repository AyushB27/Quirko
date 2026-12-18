import { useId, useState } from "react";
import { motion, useReducedMotion } from "framer-motion";

export type QuirkExpression =
  | "curious"
  | "excited"
  | "thinking"
  | "confused"
  | "encouraging"
  | "celebrating"
  | "resting";

export type QuirkProp = "none" | "book" | "document" | "sparks";

interface QuirkMascotProps {
  expression?: QuirkExpression;
  prop?: QuirkProp;
  size?: number;
  className?: string;
  animateOnMount?: boolean;
  interactive?: boolean;
}

const EXPRESSION_MOTION: Record<
  QuirkExpression,
  { rotate: number; y: number[]; scale: number }
> = {
  curious: { rotate: -3, y: [0, -3, 0], scale: 1 },
  excited: { rotate: 0, y: [0, -6, 0], scale: 1.04 },
  thinking: { rotate: 4, y: [0, -1.5, 0], scale: 1 },
  confused: { rotate: -6, y: [0, -2, 0], scale: 1 },
  encouraging: { rotate: 2, y: [0, -3, 0], scale: 1.01 },
  celebrating: { rotate: 0, y: [0, -7, 0], scale: 1.05 },
  resting: { rotate: 0, y: [0, 1.5, 0], scale: 0.99 },
};

export function QuirkMascot({
  expression = "curious",
  prop = "none",
  size = 88,
  className = "",
  animateOnMount = true,
  interactive = true,
}: QuirkMascotProps) {
  const uid = useId().replace(/:/g, "");
  const [winking, setWinking] = useState(false);
  const prefersReducedMotion = useReducedMotion();
  const motionPreset = EXPRESSION_MOTION[expression];
  const isSparking =
    prop === "sparks" || expression === "excited" || expression === "celebrating";

  function triggerPlayfulWink() {
    if (!interactive) return;
    setWinking(true);
    window.setTimeout(() => setWinking(false), 480);
  }

  return (
    <motion.div
      onClick={triggerPlayfulWink}
      onHoverStart={triggerPlayfulWink}
      whileHover={interactive && !prefersReducedMotion ? { scale: 1.08, rotate: 3 } : undefined}
      whileTap={interactive && !prefersReducedMotion ? { scale: 0.92, rotate: -4 } : undefined}
      className={`inline-flex items-center justify-center select-none shrink-0 ${
        interactive ? "cursor-pointer" : ""
      } ${className}`}
      style={{ width: size, height: size }}
      initial={animateOnMount && !prefersReducedMotion ? { opacity: 0, scale: 0.86, y: 8 } : false}
      animate={
        prefersReducedMotion
          ? { opacity: 1, scale: 1, rotate: 0, y: 0 }
          : {
              opacity: 1,
              scale: motionPreset.scale,
              rotate: motionPreset.rotate,
              y: motionPreset.y,
            }
      }
      transition={
        prefersReducedMotion
          ? { duration: 0.01 }
          : {
              opacity: { duration: 0.22 },
              scale: { type: "spring", stiffness: 320, damping: 18 },
              rotate: { type: "spring", stiffness: 220, damping: 16 },
              y: {
                duration: expression === "celebrating" || expression === "excited" ? 0.65 : 2.8,
                repeat: Infinity,
                repeatType: "mirror",
                ease: "easeInOut",
              },
            }
      }
      aria-label={`Quirk mascot (${expression})`}
      role="img"
    >
      <svg
        viewBox="0 0 132 132"
        width={size}
        height={size}
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
      >
        <defs>
          {/* Soft 3D clay lavender sphere shading */}
          <radialGradient id={`bodyGrad-${uid}`} cx="36%" cy="28%" r="74%">
            <stop offset="0%" stopColor="#D6CCFF" />
            <stop offset="42%" stopColor="#A68EFF" />
            <stop offset="85%" stopColor="#7C5FE6" />
            <stop offset="100%" stopColor="#6348C9" />
          </radialGradient>
          {/* Soft 3D tangerine ear & antenna shading */}
          <radialGradient id={`orangeGrad-${uid}`} cx="34%" cy="30%" r="72%">
            <stop offset="0%" stopColor="#FFD28A" />
            <stop offset="50%" stopColor="#FF9E42" />
            <stop offset="100%" stopColor="#E27121" />
          </radialGradient>
          <radialGradient id={`eyeIris-${uid}`} cx="40%" cy="38%" r="65%">
            <stop offset="0%" stopColor="#46287E" />
            <stop offset="100%" stopColor="#1B1038" />
          </radialGradient>
          <filter id={`clayShadow-${uid}`} x="-15%" y="-15%" width="130%" height="135%">
            <feDropShadow dx="0" dy="6" stdDeviation="5" floodColor="#17182B" floodOpacity="0.16" />
          </filter>
        </defs>

        {/* Ground shadow */}
        <ellipse cx="66" cy="118" rx="34" ry="5.5" fill="#17182B" fillOpacity="0.1" />

        {/* Sparkle rays when excited / celebrating / generating */}
        {isSparking && (
          <motion.g
            initial={prefersReducedMotion ? false : { opacity: 0.4, scale: 0.9 }}
            animate={
              prefersReducedMotion
                ? { opacity: 1, scale: 1 }
                : { opacity: [0.6, 1, 0.6], scale: [0.95, 1.08, 0.95] }
            }
            transition={
              prefersReducedMotion
                ? { duration: 0.01 }
                : { duration: 1.4, repeat: Infinity, ease: "easeInOut" }
            }
          >
            <path
              d="M21 29L22.7 33.3L27 35L22.7 36.7L21 41L19.3 36.7L15 35L19.3 33.3L21 29Z"
              fill="#FFB45D"
            />
            <path
              d="M111 26L112.5 29.8L116.3 31.3L112.5 32.8L111 36.6L109.5 32.8L105.7 31.3L109.5 29.8L111 26Z"
              fill="#70D6B2"
            />
            <circle cx="96" cy="16" r="2.6" fill="#FFB45D" />
          </motion.g>
        )}

        {/* Confused ? accent */}
        {expression === "confused" && (
          <text
            x="104"
            y="34"
            fill="#E27121"
            fontSize="20"
            fontWeight="800"
            fontFamily="Plus Jakarta Sans, sans-serif"
          >
            ?
          </text>
        )}

        {/* Resting Zzz accents */}
        {expression === "resting" && (
          <g fill="#7C5FE6" fontFamily="Plus Jakarta Sans, sans-serif" fontWeight="800">
            <text x="98" y="34" fontSize="13" opacity="0.85">z</text>
            <text x="108" y="25" fontSize="16" opacity="0.65">Z</text>
          </g>
        )}

        <g filter={`url(#clayShadow-${uid})`}>
          {/* Top-left & top-right plump tangerine ear-pods (matching reference character) */}
          <circle cx="30" cy="48" r="14" fill={`url(#orangeGrad-${uid})`} />
          <circle cx="102" cy="48" r="14" fill={`url(#orangeGrad-${uid})`} />

          {/* Central tangerine antenna + spherical bulb */}
          <path
            d="M61 36L63.5 22H68.5L71 36Z"
            fill={`url(#orangeGrad-${uid})`}
          />
          <ellipse cx="66" cy="36" rx="9" ry="3.2" fill="#E27121" />
          <circle cx="66" cy="16" r="9.2" fill={`url(#orangeGrad-${uid})`} />
          <ellipse
            cx="63"
            cy="12.5"
            rx="3.2"
            ry="1.8"
            transform="rotate(-24 63 12.5)"
            fill="#FFF6E4"
            fillOpacity="0.65"
          />

          {/* Main plump lavender body */}
          <path
            d="M25 74C24 49 42 33 66 33C90 33 108 49 107 74C106 98 89 112 66 112C43 112 26 98 25 74Z"
            fill={`url(#bodyGrad-${uid})`}
          />
          {/* Subtle top clay rim highlight */}
          <ellipse
            cx="53"
            cy="46"
            rx="18"
            ry="7"
            transform="rotate(-14 53 46)"
            fill="#FFFFFF"
            fillOpacity="0.18"
          />
        </g>

        {/* Left & Right Eyes */}
        {expression === "resting" ? (
          <g stroke="#321F61" strokeWidth="3.2" strokeLinecap="round">
            <path d="M40 69C44 74 51 74 55 69" />
            <path d="M77 69C81 74 88 74 92 69" />
          </g>
        ) : (
          <g>
            {/* Left Eye */}
            <circle cx="48" cy="68" r="11.2" fill="#FFFFFF" />
            <circle
              cx={expression === "thinking" ? "49.5" : expression === "confused" ? "46" : "48.8"}
              cy={expression === "thinking" ? "66.5" : "68"}
              r="7.4"
              fill={`url(#eyeIris-${uid})`}
            />
            <circle cx="51.2" cy="64.8" r="2.6" fill="#FFFFFF" />
            <circle cx="46.2" cy="70.5" r="1.2" fill="#FFFFFF" fillOpacity="0.7" />

            {/* Right Eye (winks playfully on hover/click or celebrating!) */}
            {winking || expression === "celebrating" ? (
              <path
                d="M75 70C79.5 64 88.5 64 93 70"
                stroke="#3A236E"
                strokeWidth="3.8"
                strokeLinecap="round"
              />
            ) : (
              <>
                <circle cx="84" cy="68" r="11.2" fill="#FFFFFF" />
                <circle
                  cx={expression === "thinking" ? "85.5" : expression === "confused" ? "82" : "84.5"}
                  cy={expression === "thinking" ? "66.5" : "68"}
                  r="7.4"
                  fill={`url(#eyeIris-${uid})`}
                />
                <circle cx="86.8" cy="64.8" r="2.6" fill="#FFFFFF" />
                <circle cx="81.8" cy="70.5" r="1.2" fill="#FFFFFF" fillOpacity="0.7" />
              </>
            )}
          </g>
        )}

        {/* Expressive 3D eyebrows */}
        {expression === "curious" && (
          <g stroke="#4E358E" strokeWidth="3.4" strokeLinecap="round">
            <path d="M40 53.5C44 50 51 50 55 52.5" />
            <path d="M77 54.5C81 53 87 53 91 54.5" />
          </g>
        )}
        {(expression === "excited" || expression === "celebrating" || winking) && (
          <g stroke="#4E358E" strokeWidth="3.4" strokeLinecap="round">
            <path d="M40 52C44 49 51 49 55 52" />
            <path d="M76 55C81 51.5 87 51.5 92 55" />
          </g>
        )}
        {expression === "confused" && (
          <g stroke="#4E358E" strokeWidth="3.4" strokeLinecap="round">
            <path d="M40 54.5L54 52" />
            <path d="M77 50.5L91 54.5" />
          </g>
        )}

        {/* Soft blush cheeks */}
        <ellipse cx="35" cy="78" rx="4.5" ry="2.6" fill="#FF9E42" fillOpacity="0.35" />
        <ellipse cx="97" cy="78" rx="4.5" ry="2.6" fill="#FF9E42" fillOpacity="0.35" />

        {/* Mouth */}
        {(expression === "excited" || expression === "celebrating" || expression === "encouraging") && (
          <g>
            <path
              d="M54 83C57 96 75 96 78 83C72 84.5 60 84.5 54 83Z"
              fill="#2A1752"
            />
            <ellipse cx="66" cy="90.5" rx="6.5" ry="3.2" fill="#FF8468" />
          </g>
        )}
        {expression === "curious" && (
          <ellipse cx="66" cy="86" rx="4" ry="4.8" fill="#2A1752" />
        )}
        {expression === "thinking" && (
          <path
            d="M59 86C63 85 68 85.5 72 86.8"
            stroke="#2A1752"
            strokeWidth="3.2"
            strokeLinecap="round"
          />
        )}
        {expression === "confused" && (
          <path
            d="M56 87C59 84 62 88.5 65.5 85.5C69 83 72 87.5 75 85"
            stroke="#2A1752"
            strokeWidth="3"
            strokeLinecap="round"
          />
        )}
        {expression === "resting" && (
          <path
            d="M61 85C63.5 87.5 68.5 87.5 71 85"
            stroke="#2A1752"
            strokeWidth="2.8"
            strokeLinecap="round"
          />
        )}

        {/* Thinking paw */}
        {expression === "thinking" && (
          <ellipse
            cx="49"
            cy="95"
            rx="7"
            ry="5"
            transform="rotate(-18 49 95)"
            fill="#9B8CFF"
            stroke="#6348C9"
            strokeWidth="2"
          />
        )}

        {/* Contextual props */}
        {prop === "book" && (
          <g transform="translate(44 96)">
            <path
              d="M2 5C10 2 18 2 22 6C26 2 34 2 42 5V22C34 19 26 19 22 23C18 19 10 19 2 22V5Z"
              fill="#FFF2D9"
              stroke="#17182B"
              strokeWidth="2"
              strokeLinejoin="round"
            />
            <line x1="22" y1="6" x2="22" y2="22" stroke="#17182B" strokeWidth="1.8" />
          </g>
        )}

        {prop === "document" && (
          <g transform="translate(88 78)">
            <rect
              x="0"
              y="0"
              width="25"
              height="31"
              rx="5"
              fill="#FFFFFF"
              stroke="#17182B"
              strokeWidth="2"
            />
            <line x1="5" y1="9" x2="20" y2="9" stroke="#9B8CFF" strokeWidth="2.4" strokeLinecap="round" />
            <line x1="5" y1="15" x2="17" y2="15" stroke="#70D6B2" strokeWidth="2.4" strokeLinecap="round" />
            <line x1="5" y1="21" x2="14" y2="21" stroke="#FFB45D" strokeWidth="2.4" strokeLinecap="round" />
          </g>
        )}
      </svg>
    </motion.div>
  );
}
