/**
 * A rotating 3D sphere of points behind the page. It assembles on load, leans toward the
 * cursor, scatters around it, and spins faster while the agent is working.
 * Plain canvas with a little perspective maths, so no 3D library is needed.
 */
import { useEffect, useRef } from "react";

const COLOURS = ["#4fa3ff", "#7c8cff", "#b79cff", "#e8f1ff"];
const ASSEMBLE_SECONDS = 1.8;

function makeParticles(count) {
  const golden = Math.PI * (3 - Math.sqrt(5));
  return Array.from({ length: count }, (_, i) => {
    // A Fibonacci spiral spreads points evenly over a sphere.
    const y = 1 - (i / (count - 1)) * 2;
    const ring = Math.sqrt(1 - y * y);
    const shell = Math.random() < 0.08 ? 1.15 + Math.random() * 0.35 : 0.94 + Math.random() * 0.1;
    return {
      home: [Math.cos(i * golden) * ring * shell, y * shell, Math.sin(i * golden) * ring * shell],
      from: [(Math.random() - 0.5) * 7, (Math.random() - 0.5) * 7, (Math.random() - 0.5) * 7],
      delay: Math.random() * 0.7,
      size: 0.9 + Math.random() * 1.8,
      colour: Math.random() < 0.06 ? 3 : Math.min(2, Math.floor(((y + 1) / 2) * 3)),
    };
  });
}

const easeOut = (t) => 1 - (1 - t) ** 3;
const clamp = (t) => Math.min(Math.max(t, 0), 1);

export default function ParticleSphere({ busy, dim }) {
  const canvasRef = useRef(null);
  const state = useRef({ busy, dim });
  state.current = { busy, dim };

  useEffect(() => {
    const canvas = canvasRef.current;
    const context = canvas.getContext("2d");
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const particles = makeParticles(window.innerWidth < 640 ? 1600 : 4800);
    const pointer = { x: -9999, y: -9999, leanX: 0, leanY: 0 };
    let width = 0;
    let height = 0;
    let spin = 0;
    let speed = 0.12;
    let visibility = 1;
    let frame = 0;
    const start = performance.now();
    let last = start;

    function resize() {
      const ratio = Math.min(window.devicePixelRatio || 1, 2);
      width = window.innerWidth;
      height = window.innerHeight;
      canvas.width = width * ratio;
      canvas.height = height * ratio;
      context.setTransform(ratio, 0, 0, ratio, 0, 0);
      if (still) draw(start + 10000);
    }

    function draw(now) {
      const elapsed = (now - start) / 1000;
      const step = Math.min((now - last) / 1000, 0.05);
      last = now;
      const { busy: working, dim: faded } = state.current;
      speed += ((working ? 1.1 : 0.12) - speed) * 0.04;
      spin += step * speed;

      // Fade back once there is content to read in front of it.
      const scrolled = clamp(window.scrollY / (height * 0.8));
      visibility += ((faded ? 0.3 : 1 - scrolled * 0.75) - visibility) * 0.08;

      const targetX = pointer.x < 0 ? 0 : pointer.x / width - 0.5;
      const targetY = pointer.y < 0 ? 0 : pointer.y / height - 0.5;
      pointer.leanX += (targetX - pointer.leanX) * 0.05;
      pointer.leanY += (targetY - pointer.leanY) * 0.05;

      const radius = Math.min(width * 0.42, height * 0.4);
      const centreX = width / 2;
      const centreY = height * 0.44 - Math.min(window.scrollY * 0.25, height * 0.2);
      const turn = spin + pointer.leanX * 1.4;
      const tip = -0.25 + pointer.leanY * 0.9;
      const cosTurn = Math.cos(turn);
      const sinTurn = Math.sin(turn);
      const cosTip = Math.cos(tip);
      const sinTip = Math.sin(tip);

      context.clearRect(0, 0, width, height);
      context.globalCompositeOperation = "lighter";

      // A soft light inside the sphere, so it reads as one glowing body.
      const glow = context.createRadialGradient(centreX, centreY, radius * 0.2, centreX, centreY, radius * 1.5);
      glow.addColorStop(0, "rgba(70, 90, 220, 0.10)");
      glow.addColorStop(0.62, "rgba(80, 130, 255, 0.16)");
      glow.addColorStop(1, "rgba(80, 130, 255, 0)");
      context.globalAlpha = visibility * clamp(elapsed / 2);
      context.fillStyle = glow;
      context.fillRect(0, 0, width, height);

      for (const p of particles) {
        const arrived = easeOut(clamp((elapsed - p.delay) / ASSEMBLE_SECONDS));
        const breathe = 1 + 0.035 * Math.sin(elapsed * (working ? 5 : 1.3) + p.home[1] * 6 + p.home[0] * 4);
        const x = p.from[0] + (p.home[0] * breathe - p.from[0]) * arrived;
        const y = p.from[1] + (p.home[1] * breathe - p.from[1]) * arrived;
        const z = p.from[2] + (p.home[2] * breathe - p.from[2]) * arrived;

        const turnedX = x * cosTurn - z * sinTurn;
        const turnedZ = x * sinTurn + z * cosTurn;
        const tippedY = y * cosTip - turnedZ * sinTip;
        const depth = y * sinTip + turnedZ * cosTip;
        const perspective = 3 / Math.max(3 + depth, 0.6);

        let screenX = centreX + turnedX * radius * perspective;
        let screenY = centreY + tippedY * radius * perspective;
        const dx = screenX - pointer.x;
        const dy = screenY - pointer.y;
        const distance = Math.hypot(dx, dy);
        if (distance < 130 && distance > 0) {
          const push = (1 - distance / 130) ** 2 * 60;
          screenX += (dx / distance) * push;
          screenY += (dy / distance) * push;
        }

        const near = clamp((1 - depth) / 2); // front points are brighter and bigger
        const rim = clamp(1 - Math.abs(depth)) ** 4; // and the outline catches the light
        context.globalAlpha = clamp(0.12 + near * 0.55 + rim * 0.45) * visibility * arrived;
        context.fillStyle = COLOURS[p.colour];
        const size = p.size * perspective * (0.6 + near * 0.7 + rim * 0.35);
        context.fillRect(screenX, screenY, size, size);
      }
    }

    function loop(now) {
      draw(now);
      frame = requestAnimationFrame(loop);
    }

    const move = (event) => {
      pointer.x = event.clientX;
      pointer.y = event.clientY;
    };
    const leave = () => {
      pointer.x = -9999;
      pointer.y = -9999;
    };

    resize();
    window.addEventListener("resize", resize);
    if (!still) {
      window.addEventListener("pointermove", move);
      document.documentElement.addEventListener("pointerleave", leave);
      frame = requestAnimationFrame(loop);
    }
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener("resize", resize);
      window.removeEventListener("pointermove", move);
      document.documentElement.removeEventListener("pointerleave", leave);
    };
  }, []);

  return <canvas ref={canvasRef} className="sphere" aria-hidden="true" />;
}
