import { useEffect, useState } from "react";
import { motion, type HTMLMotionProps } from "framer-motion";

export function TactileButton({
  children,
  className = "",
  disabled,
  ...props
}: HTMLMotionProps<"button">) {
  return (
    <motion.button
      whileHover={disabled ? undefined : { y: -2, scale: 1.015 }}
      whileTap={disabled ? undefined : { y: 1.5, scale: 0.975 }}
      transition={{ type: "spring", stiffness: 450, damping: 22 }}
      disabled={disabled}
      className={`cursor-pointer disabled:cursor-not-allowed ${className}`}
      {...props}
    >
      {children}
    </motion.button>
  );
}

export function InteractiveCard({
  children,
  className = "",
  ...props
}: HTMLMotionProps<"div">) {
  return (
    <motion.div
      whileHover={{ y: -3, transition: { type: "spring", stiffness: 380, damping: 24 } }}
      className={className}
      {...props}
    >
      {children}
    </motion.div>
  );
}

export function AnimatedNumber({ value, suffix = "" }: { value: number; suffix?: string }) {
  const [display, setDisplay] = useState(value);

  useEffect(() => {
    const start = display;
    const diff = value - start;
    if (diff === 0) return;
    const durationMs = 360;
    const started = performance.now();
    let frame = 0;

    function step(now: number) {
      const t = Math.min(1, (now - started) / durationMs);
      const eased = 1 - Math.pow(1 - t, 3);
      setDisplay(Math.round(start + diff * eased));
      if (t < 1) {
        frame = requestAnimationFrame(step);
      }
    }

    frame = requestAnimationFrame(step);
    return () => cancelAnimationFrame(frame);
  }, [value]);

  return (
    <span>
      {display}
      {suffix}
    </span>
  );
}
