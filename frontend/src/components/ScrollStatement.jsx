/** A sentence that lights up word by word as it scrolls into view. */
import { useEffect, useRef, useState } from "react";

export default function ScrollStatement({ text }) {
  const ref = useRef(null);
  const [progress, setProgress] = useState(0);

  useEffect(() => {
    function update() {
      const { top } = ref.current.getBoundingClientRect();
      setProgress(Math.min(Math.max((window.innerHeight * 0.95 - top) / (window.innerHeight * 0.45), 0), 1));
    }
    update();
    window.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", update);
    return () => {
      window.removeEventListener("scroll", update);
      window.removeEventListener("resize", update);
    };
  }, []);

  const words = text.split(" ");
  return (
    <p ref={ref} className="statement">
      {words.map((word, i) => (
        <span key={i} style={{ opacity: 0.14 + 0.86 * Math.min(Math.max(progress * words.length - i, 0), 1) }}>
          {word}{" "}
        </span>
      ))}
    </p>
  );
}
