// C5, E5, G5, then the C6 chord: [frequency, start, length]
const NOTES = [
    [523.25, 0, 0.16],
    [659.25, 0.13, 0.16],
    [783.99, 0.26, 0.16],
    [1046.5, 0.4, 0.95],
    [783.99, 0.4, 0.95],
    [659.25, 0.4, 0.95],
];

/** A short fanfare, synthesized: no audio file to load. */
export class Fanfare {
    /** @param {Function} onChange called when the browser allows or blocks the sound */
    constructor(onChange) {
        const Context = window.AudioContext || window.webkitAudioContext;
        this.context = Context ? new Context() : null;
        this.context?.addEventListener("statechange", onChange);
    }

    /** Browsers keep the sound off until the first click on the page. */
    get blocked() {
        return this.context?.state === "suspended";
    }

    async unlock() {
        if (this.blocked) {
            await this.context.resume();
        }
    }

    play() {
        if (!this.context || this.blocked) {
            return;
        }
        const now = this.context.currentTime + 0.03;
        const output = this.context.createGain();
        output.gain.value = 0.22;
        const filter = this.context.createBiquadFilter();
        filter.type = "lowpass";
        filter.frequency.value = 3200;
        filter.connect(output).connect(this.context.destination);
        for (const [frequency, start, length] of NOTES) {
            for (const [type, detune, level] of [
                ["sawtooth", -5, 0.3],
                ["sawtooth", 5, 0.3],
                ["triangle", 0, 0.6],
            ]) {
                const oscillator = this.context.createOscillator();
                const gain = this.context.createGain();
                oscillator.type = type;
                oscillator.frequency.value = frequency;
                oscillator.detune.value = detune;
                gain.gain.setValueAtTime(0, now + start);
                gain.gain.linearRampToValueAtTime(level, now + start + 0.02);
                gain.gain.exponentialRampToValueAtTime(0.001, now + start + length);
                oscillator.connect(gain).connect(filter);
                oscillator.start(now + start);
                oscillator.stop(now + start + length + 0.05);
            }
        }
    }

    close() {
        this.context?.close();
    }
}
