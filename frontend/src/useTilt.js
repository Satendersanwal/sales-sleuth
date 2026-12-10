/**
 * 3D hover: any element with data-tilt="<degrees>" leans toward the cursor, with a soft
 * light where the cursor is. One listener serves the whole page, including cards that
 * appear later.
 */
import { useEffect } from "react";

export function useTilt() {
  useEffect(() => {
    // Touch screens have no hover, and some people ask for less motion.
    if (window.matchMedia("(hover: none), (prefers-reduced-motion: reduce)").matches) return;
    let current = null;

    function release() {
      if (!current) return;
      current.classList.remove("tilting");
      current.style.removeProperty("--rx");
      current.style.removeProperty("--ry");
      current = null;
    }

    function move(event) {
      const card = event.target.closest?.("[data-tilt]");
      if (card !== current) release();
      if (!card) return;
      current = card;
      const box = card.getBoundingClientRect();
      const x = (event.clientX - box.left) / box.width;
      const y = (event.clientY - box.top) / box.height;
      const strength = Number(card.dataset.tilt);
      card.classList.add("tilting");
      card.style.setProperty("--rx", `${(0.5 - y) * strength}deg`);
      card.style.setProperty("--ry", `${(x - 0.5) * strength}deg`);
      card.style.setProperty("--mx", `${x * 100}%`);
      card.style.setProperty("--my", `${y * 100}%`);
    }

    document.addEventListener("pointermove", move);
    document.documentElement.addEventListener("pointerleave", release);
    return () => {
      document.removeEventListener("pointermove", move);
      document.documentElement.removeEventListener("pointerleave", release);
    };
  }, []);
}
