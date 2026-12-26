import {Component, onMounted, onWillStart, onWillUnmount, useExternalListener, useRef, useState} from "@odoo/owl";
import {browser} from "@web/core/browser/browser";
import {formatCurrency} from "@web/core/currency";
import {deserializeDateTime} from "@web/core/l10n/dates";
import {_t} from "@web/core/l10n/translation";
import {registry} from "@web/core/registry";
import {user} from "@web/core/user";
import {useService} from "@web/core/utils/hooks";
import {standardActionServiceProps} from "@web/webclient/actions/action_service";
import {AnimatedNumber} from "./animated_number.esm";
import {fireConfetti} from "./confetti.esm";
import {Fanfare} from "./fanfare.esm";

const {DateTime} = luxon;

const SIGNAL = "deltatech_sale_live_wall/changed";
const REFRESH_EVERY = 60000;
const CELEBRATION = 6500;
// More orders than this, arrived together, are celebrated in one go
const ONE_BY_ONE = 3;
const HIDE_CONTROLS_AFTER = 4000;
const CHART_HEIGHT = 300;
const CHART_WIDTH = 1000;

/** The figures follow the time zone of the user, so the clock does too, whatever the TV is set to. */
const currentTime = () => DateTime.now().setZone(user.tz || "local");

export class LiveWall extends Component {
    static template = "deltatech_sale_live_wall.LiveWall";
    static components = {AnimatedNumber};
    static props = {...standardActionServiceProps};

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.busService = useService("bus_service");
        this.root = useRef("root");
        this.canvas = useRef("canvas");
        this.still = browser.matchMedia("(prefers-reduced-motion: reduce)").matches;
        this.state = useState({
            period: browser.localStorage.getItem("live_wall.period") || "month",
            sound: browser.localStorage.getItem("live_wall.sound") !== "off",
            soundBlocked: false,
            data: null,
            moves: {},
            celebration: null,
            online: true,
            controls: true,
            fullscreen: false,
            now: currentTime(),
        });
        this.queue = [];
        this.known = new Set();

        onWillStart(async () => {
            const data = await this.orm.call("sale.order", "get_live_wall_data", [this.state.period]);
            this.openedAt = data.now;
            this.readAt = data.now;
            data.latest.forEach((order) => this.known.add(order.id));
            this.state.data = data;
        });
        onMounted(() => {
            this.fanfare = new Fanfare(() => (this.state.soundBlocked = this.fanfare.blocked));
            this.state.soundBlocked = this.fanfare.blocked;
            this.onSignal = ({company_id}) => {
                if (company_id === this.state.data.company.id) {
                    this.refresh();
                }
            };
            this.busService.subscribe(SIGNAL, this.onSignal);
            this.busService.start();
            this.poll = browser.setInterval(() => this.refresh(), REFRESH_EVERY);
            this.clock = browser.setInterval(() => (this.state.now = currentTime()), 1000);
            this.showControls();
            this.keepAwake();
        });
        onWillUnmount(() => {
            this.busService.unsubscribe(SIGNAL, this.onSignal);
            browser.clearInterval(this.poll);
            browser.clearInterval(this.clock);
            browser.clearTimeout(this.controlsTimer);
            browser.clearTimeout(this.celebrationTimer);
            this.stopConfetti?.();
            this.fanfare.close();
            this.wakeLock?.release();
        });
        useExternalListener(document, "visibilitychange", () => {
            if (document.visibilityState === "visible") {
                this.keepAwake();
                this.refresh();
            }
        });
        useExternalListener(document, "fullscreenchange", () => {
            this.state.fullscreen = Boolean(document.fullscreenElement);
        });
    }

    // Data

    async refresh() {
        if (this.loading) {
            this.again = true;
            return;
        }
        this.loading = true;
        const period = this.state.period;
        try {
            const data = await this.orm.silent.call("sale.order", "get_live_wall_data", [period, this.readAt]);
            this.state.online = true;
            if (period === this.state.period) {
                this.receive(data);
            } else {
                this.again = true;
            }
        } catch {
            this.state.online = false;
        } finally {
            this.loading = false;
        }
        if (this.again) {
            this.again = false;
            await this.refresh();
        }
    }

    /** New orders are celebrated first; the figures change when the celebration ends. */
    receive(data) {
        const fresh = data.latest.filter((order) => !this.known.has(order.id) && order.date >= this.openedAt);
        data.latest.forEach((order) => this.known.add(order.id));
        this.readAt = data.now;
        this.pending = data;
        if (fresh.length > ONE_BY_ONE) {
            this.queue.push({
                title: _t("New sales!"),
                name: _t("%s orders confirmed", fresh.length),
                amount: fresh.reduce((sum, order) => sum + order.amount, 0),
            });
        } else {
            fresh.reverse().forEach((order) =>
                this.queue.push({
                    title: _t("New sale!"),
                    name: order.user_name || _t("New order"),
                    userId: order.user_id,
                    reference: order.name,
                    amount: order.amount,
                })
            );
        }
        if (!this.state.celebration) {
            this.next();
        }
    }

    apply(data) {
        const ranks = Object.fromEntries(this.state.data.leaders.map((leader, rank) => [leader.id, rank]));
        const moves = {};
        if (data.period === this.state.data.period) {
            data.leaders.forEach((leader, rank) => {
                const before = ranks[leader.id] ?? this.state.data.leaders.length;
                if (before > rank && this.state.data.leaders.length) {
                    moves[leader.id] = before - rank;
                }
            });
        }
        if (Object.keys(moves).length || data.period !== this.state.data.period) {
            this.state.moves = moves;
        }
        this.state.data = data;
    }

    // Celebration

    next() {
        browser.clearTimeout(this.celebrationTimer);
        this.stopConfetti?.();
        this.state.celebration = this.queue.shift() || null;
        if (!this.state.celebration) {
            if (this.pending) {
                this.apply(this.pending);
                this.pending = null;
            }
            return;
        }
        if (this.state.sound) {
            this.fanfare.play();
        }
        if (!this.still) {
            this.stopConfetti = fireConfetti(this.canvas.el);
        }
        this.celebrationTimer = browser.setTimeout(() => this.next(), CELEBRATION);
    }

    /** A celebration without an order, to try the sound and the size on the TV. */
    preview() {
        this.queue.push({
            title: _t("New sale!"),
            name: user.name,
            userId: user.userId,
            reference: _t("Test"),
            amount: this.state.data.average || 1000,
        });
        if (!this.state.celebration) {
            this.next();
        }
    }

    // Controls

    setPeriod(period) {
        this.state.period = period;
        browser.localStorage.setItem("live_wall.period", period);
        this.refresh();
    }

    async toggleSound() {
        this.state.sound = !this.state.sound;
        browser.localStorage.setItem("live_wall.sound", this.state.sound ? "on" : "off");
    }

    async unlockSound() {
        if (this.state.soundBlocked) {
            await this.fanfare.unlock();
            this.state.soundBlocked = this.fanfare.blocked;
        }
    }

    toggleFullscreen() {
        if (document.fullscreenElement) {
            document.exitFullscreen();
        } else {
            this.root.el.requestFullscreen();
        }
    }

    close() {
        if (document.fullscreenElement) {
            document.exitFullscreen();
        }
        this.action.doAction("sale.action_quotations_with_onboarding", {clearBreadcrumbs: true});
    }

    showControls() {
        this.state.controls = true;
        browser.clearTimeout(this.controlsTimer);
        this.controlsTimer = browser.setTimeout(() => (this.state.controls = false), HIDE_CONTROLS_AFTER);
    }

    /** A TV must not go to sleep; the browser may refuse, which changes nothing else. */
    async keepAwake() {
        try {
            this.wakeLock = await navigator.wakeLock?.request("screen");
        } catch {
            this.wakeLock = null;
        }
    }

    // Display

    get periods() {
        return [
            {id: "today", label: _t("Today")},
            {id: "week", label: _t("Week")},
            {id: "month", label: _t("Month")},
        ];
    }

    get soundLabel() {
        return this.state.sound ? _t("Turn the sound off") : _t("Turn the sound on");
    }

    get title() {
        return {
            today: _t("Sales today"),
            week: _t("Sales this week"),
            month: _t("Sales this month"),
        }[this.state.data.period];
    }

    get comparison() {
        const {total, previous, period} = this.state.data;
        if (!previous) {
            return null;
        }
        const change = Math.round((total / previous - 1) * 100);
        return {
            up: change > 0,
            down: change < 0,
            value: `${Math.abs(change)}%`,
            label: {
                today: _t("against yesterday at this hour"),
                week: _t("against last week at this moment"),
                month: _t("against last month at this moment"),
            }[period],
        };
    }

    get target() {
        const {target, total} = this.state.data;
        return target
            ? {percent: Math.round((total / target) * 100), width: Math.min((total / target) * 100, 100)}
            : null;
    }

    get leaders() {
        const {leaders} = this.state.data;
        const best = leaders[0]?.amount || 1;
        // The order of the elements never changes: only their rank does, so that the rows slide
        return leaders
            .map((leader, rank) => ({
                ...leader,
                rank,
                width: Math.max((leader.amount / best) * 100, 0),
                move: this.state.moves[leader.id],
            }))
            .sort((a, b) => a.id - b.id);
    }

    get chart() {
        const {current, previous, size} = this.state.data.series;
        const top = Math.max(...current, ...previous, 1) * 1.06;
        const last = current.length - 1;
        // Today, the curve ends at this minute, not at the end of the hour
        const minutes = this.state.data.period === "today" ? this.state.now.minute / 60 : 1;
        const x = (index, part = 1) => ((index + part) / size) * CHART_WIDTH;
        const y = (value) => CHART_HEIGHT - (value / top) * CHART_HEIGHT;
        const line = (values, part) =>
            `M0,${CHART_HEIGHT} ` +
            values.map((v, i) => `L${x(i, i === last ? part : 1).toFixed(1)},${y(v).toFixed(1)}`).join(" ");
        return {
            current: line(current, minutes),
            area: `${line(current, minutes)} L${x(last, minutes)},${CHART_HEIGHT} Z`,
            previous: line(previous),
            dot: `left: ${x(last, minutes) / 10}%; top: ${(y(current[last]) / CHART_HEIGHT) * 100}%;`,
        };
    }

    get ticks() {
        const {period, series} = this.state.data;
        const start = this.state.now.startOf("day");
        const ticks = [];
        for (let i = 0; i < series.size; i++) {
            if (period === "today" && i % 3 === 2) {
                ticks.push({at: i, label: String(i + 1)});
            } else if (period === "week") {
                ticks.push({at: i, label: start.minus({days: start.weekday - 1 - i}).toFormat("ccc")});
            } else if (period === "month" && (i === 0 || i % 5 === 4) && i < 30) {
                ticks.push({at: i, label: String(i + 1)});
            }
        }
        return ticks.map((tick) => ({...tick, style: `left: ${((tick.at + 1) / series.size) * 100}%`}));
    }

    get previousLabel() {
        return {today: _t("Yesterday"), week: _t("Last week"), month: _t("Last month")}[this.state.data.period];
    }

    get latest() {
        return this.state.data.latest.slice(0, 5).map((order) => ({
            ...order,
            ago: this.ago(deserializeDateTime(order.date)),
        }));
    }

    ago(date) {
        return this.state.now.diff(date).as("seconds") < 60
            ? _t("just now")
            : date.toRelative({base: this.state.now, style: "short"});
    }

    get time() {
        return this.state.now.toLocaleString(DateTime.TIME_SIMPLE);
    }

    get date() {
        return this.state.now.toLocaleString({weekday: "long", day: "numeric", month: "long"});
    }

    money = (value) => formatCurrency(value, this.state.data.currency_id, {digits: [69, 0]});

    integer = (value) => String(Math.round(value));

    avatar(userId) {
        return `/web/image/res.users/${userId}/avatar_256`;
    }
}

registry.category("actions").add("deltatech_sale_live_wall", LiveWall);
