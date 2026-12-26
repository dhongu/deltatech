import {Component, onWillUnmount, onWillUpdateProps, useState} from "@odoo/owl";
import {browser} from "@web/core/browser/browser";

const DURATION = 1600;

/** A figure that counts from the old value to the new one. */
export class AnimatedNumber extends Component {
    static template = "deltatech_sale_live_wall.AnimatedNumber";
    static props = {
        value: Number,
        format: Function,
        from: {type: Number, optional: true},
        still: {type: Boolean, optional: true},
    };

    setup() {
        this.state = useState({value: this.props.from ?? this.props.value});
        onWillUpdateProps((next) => {
            if (next.value !== this.props.value) {
                this.countTo(next.value, next.still);
            }
        });
        onWillUnmount(() => browser.cancelAnimationFrame(this.frame));
        if (this.state.value !== this.props.value) {
            this.countTo(this.props.value, this.props.still);
        }
    }

    countTo(target, still) {
        browser.cancelAnimationFrame(this.frame);
        if (still) {
            this.state.value = target;
            return;
        }
        const from = this.state.value;
        const start = browser.performance.now();
        const step = (now) => {
            const progress = Math.min(Math.max((now - start) / DURATION, 0), 1);
            const eased = 1 - Math.pow(1 - progress, 4);
            this.state.value = progress === 1 ? target : from + (target - from) * eased;
            if (progress < 1) {
                this.frame = browser.requestAnimationFrame(step);
            }
        };
        this.frame = browser.requestAnimationFrame(step);
    }
}
