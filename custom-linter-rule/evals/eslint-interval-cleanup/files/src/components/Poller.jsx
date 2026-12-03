import { useEffect, useRef } from "react";

export function Poller({ onTick, every = 2000 }) {
  const timer = useRef(null);
  useEffect(() => {
    timer.current = setInterval(onTick, every);
    return function stop() {
      clearInterval(timer.current);
    };
  }, [onTick, every]);
  return null;
}
