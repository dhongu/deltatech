import {browser} from "@web/core/browser/browser";

const COLORS = ["#ffc53d", "#7be06b", "#ff7a59", "#5cc8ff", "#f5f2e8", "#e26bd0"];
const GRAVITY = 0.00085;
const LIFE = 5200;

function burst(width, height, fromLeft) {
    const pieces = [];
    for (let i = 0; i < 130; i++) {
        const angle = (fromLeft ? -1 : -2.14) + (Math.random() - 0.5) * 0.75;
        const speed = (0.55 + Math.random() * 0.75) * Math.sqrt(height / 900);
        pieces.push({
            x: fromLeft ? 0 : width,
            y: height * 0.92,
            vx: Math.cos(angle) * speed * (width / height) * 0.75,
            vy: Math.sin(angle) * speed * 1.25,
            size: (7 + Math.random() * 9) * (height / 900),
            color: COLORS[i % COLORS.length],
            round: i % 4 === 0,
            spin: Math.random() * Math.PI,
            spinSpeed: (Math.random() - 0.5) * 0.012,
            sway: Math.random() * Math.PI * 2,
        });
    }
    return pieces;
}

/**
 * Two confetti cannons, from the lower corners of the canvas.
 *
 * @param {HTMLCanvasElement} canvas
 * @returns {Function} stops the confetti
 */
export function fireConfetti(canvas) {
    const context = canvas.getContext("2d");
    const width = (canvas.width = canvas.offsetWidth);
    const height = (canvas.height = canvas.offsetHeight);
    const pieces = [...burst(width, height, true), ...burst(width, height, false)];
    const start = browser.performance.now();
    let last = start;
    let frame = null;

    const draw = (now) => {
        const elapsed = Math.min(now - last, 40);
        last = now;
        context.clearRect(0, 0, width, height);
        const age = now - start;
        context.globalAlpha = Math.max(Math.min((LIFE - age) / 900, 1), 0);
        for (const piece of pieces) {
            const drag = Math.pow(0.9988, elapsed);
            piece.vx *= drag;
            piece.vy = piece.vy * drag + GRAVITY * elapsed * (height / 900);
            piece.x += piece.vx * elapsed + Math.sin(age / 300 + piece.sway) * 0.6;
            piece.y += piece.vy * elapsed;
            piece.spin += piece.spinSpeed * elapsed;
            context.save();
            context.translate(piece.x, piece.y);
            context.rotate(piece.spin);
            context.scale(1, Math.cos(piece.spin * 2.3));
            context.fillStyle = piece.color;
            if (piece.round) {
                context.beginPath();
                context.arc(0, 0, piece.size / 2, 0, Math.PI * 2);
                context.fill();
            } else {
                context.fillRect(-piece.size / 2, -piece.size / 4, piece.size, piece.size / 2);
            }
            context.restore();
        }
        if (age < LIFE) {
            frame = browser.requestAnimationFrame(draw);
        } else {
            context.clearRect(0, 0, width, height);
        }
    };
    frame = browser.requestAnimationFrame(draw);
    return () => {
        browser.cancelAnimationFrame(frame);
        context.clearRect(0, 0, width, height);
    };
}
