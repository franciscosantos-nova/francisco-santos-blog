"""Daily, monthly and yearly charts for /projects/still-at-the-party.

charts_html() returns one HTML string for rx.html(). Every view is drawn at
build time and the tabs are radio buttons plus CSS, so the page needs no State
and no JavaScript. Titles and labels are computed from the data, so they change
with every daily build.
"""

from __future__ import annotations

from datetime import date
from html import escape

from ..data.party import Day, last_per_period, series
from ..theme import Color

DECLINE = "#B45309"
PERIODS = (("daily", "Daily"), ("monthly", "Monthly"), ("yearly", "Yearly"))
METRICS = (
    # key, tab, field, divisor, bet line, bet label
    ("supply", "Supply", "supply_usd", 1e9, 310, "Bet: $310B"),
    ("share", "USDT + USDC share", "top2_share", 1, 80, "Bet: 80%"),
    ("ousd", "Open USD", "ousd_usd", 1e9, 5, "Bet: $5B"),
)
# Day, label, short label for phones
EVENTS = {"supply": (("2026-10-29", "Oct 29: Binance theft", "Binance theft"),)}
SIZES = (("wide", 860, 320), ("narrow", 340, 270))
DAILY_POINTS = 91  # today and the 90 days before
MONTHS = 12
FIRST_YEAR = "2018"

Points = list[tuple[str, float]]


def _day(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d:%b} {d.day}"


def _month(iso: str) -> str:
    return f"{date.fromisoformat(iso):%b}"


def _value(key: str, value: float) -> str:
    if key == "share":
        return f"{value:.1f}%"
    return f"${value:.2f}B" if value < 10 else f"${value:.1f}B"


def _ticks(low: float, high: float, target: int = 5) -> list[float]:
    """Round axis values covering low to high."""
    span = (high - low) or abs(high) or 1
    size = 10.0 ** (len(str(int(span * 1000))) - 4)
    step = next(s for s in (size * m for m in (0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50)) if span / s <= target)
    first = int(low // step)
    ticks = [first * step]
    while ticks[-1] < high - step * 1e-9:
        ticks.append((first + len(ticks)) * step)
    return ticks


def _text(x, y, content, anchor="start", strong=False, on_bar=False) -> str:
    """Text with a background-colored outline, so it reads on top of lines."""
    if on_bar:
        style = f'fill="{Color.bg}" font-weight="600"'
    else:
        color = f'fill="{Color.text}" font-weight="600"' if strong else f'fill="{Color.text_muted}"'
        style = f'{color} paint-order="stroke" stroke="{Color.bg}" stroke-width="4"'
    return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" {style}>{escape(content)}</text>'


class _Plot:
    """Scales, grid and bet line shared by the line and bar charts."""

    def __init__(self, key: str, width: int, height: int, low: float, high: float):
        self.key, self.width, self.height = key, width, height
        self.left, self.right, self.top, self.bottom = 50, 14, 30, 30
        self.ticks = _ticks(low, high)
        self.low, self.high = self.ticks[0], self.ticks[-1]
        self.parts: list[str] = []

    def y(self, value: float) -> float:
        inner = self.height - self.top - self.bottom
        return self.top + (self.high - value) / (self.high - self.low) * inner

    def grid(self) -> None:
        for tick in self.ticks:
            label = f"{tick:g}%" if self.key == "share" else f"{'-' if tick < 0 else ''}${abs(tick):g}"
            y = self.y(tick)
            self.parts.append(
                f'<line x1="{self.left}" x2="{self.width - self.right}" y1="{y:.1f}" '
                f'y2="{y:.1f}" stroke="{Color.border}"/>' + _text(self.left - 8, y + 4, label, "end")
            )

    def bet(self, value: float, label: str) -> None:
        if not self.low <= value <= self.high:
            return
        y = self.y(value)
        self.parts.append(
            f'<line x1="{self.left}" x2="{self.width - self.right}" y1="{y:.1f}" y2="{y:.1f}" '
            f'stroke="{Color.text}" stroke-width="1.5" stroke-dasharray="5 4"/>'
            + _text(self.left + 4, y - 8, label, "start", True)
        )

    def svg(self, name: str, summary: str) -> str:
        return (
            f'<svg class="pc-{name}" viewBox="0 0 {self.width} {self.height}" role="img" '
            f'aria-label="{escape(summary)}" font-size="13" font-family="inherit">'
            + "".join(self.parts)
            + "</svg>"
        )


def _line(key, points: Points, bet, bet_label, labels: dict[int, str], size, summary, events=()):
    name, width, height = size
    values = [v for _, v in points]
    plot = _Plot(key, width, height, min(*values, bet) if key != "ousd" else 0, max(*values, bet))
    plot.grid()
    last = len(points) - 1
    x = lambda i: plot.left + 8 + i / max(last, 1) * (width - plot.left - plot.right - 16)

    for index, label in labels.items():
        anchor = "end" if index == last else "middle" if index else "start"
        plot.parts.append(_text(x(index), height - 8, label, anchor))
    dates = [d for d, _ in points]
    for when, long_label, short_label in events:
        if when not in dates:
            continue
        i = dates.index(when)
        y = plot.y(values[i])
        label = short_label if name == "narrow" else long_label
        flip = x(i) < plot.left + len(label) * 7
        plot.parts.append(
            f'<line x1="{x(i):.1f}" x2="{x(i):.1f}" y1="{y:.1f}" y2="{y + 56:.1f}" stroke="{DECLINE}"/>'
            + _text(x(i) + (6 if flip else -6), y + 60, label, "start" if flip else "end")
        )
    path = "L".join(f"{x(i):.1f} {plot.y(v):.1f}" for i, v in enumerate(values))
    plot.parts.append(
        f'<path d="M{path}" fill="none" stroke="{Color.accent}" stroke-width="2.5" stroke-linejoin="round"/>'
    )
    plot.bet(bet, bet_label)
    marked = range(len(points)) if len(points) <= 13 else (last,)
    for i in marked:
        plot.parts.append(
            f'<circle cx="{x(i):.1f}" cy="{plot.y(values[i]):.1f}" r="{5 if i == last else 3.5}" '
            f'fill="{Color.accent}" stroke="{Color.bg}" stroke-width="2"/>'
        )
    above = values[-1] >= values[-2] if last else True
    room = plot.y(values[-1]) + 22 < height - plot.bottom
    offset = -12 if above or not room else 22
    plot.parts.append(_text(x(last), plot.y(values[-1]) + offset, _value(key, values[-1]), "end", True))
    return plot.svg(name, summary)


def _bars(key, points: Points, bet, bet_label, labels: list[str], size, summary, signed=False):
    name, width, height = size
    values = [v for _, v in points]
    low = min(0, *values)
    high = max(0, *values) if bet is None else max(*values, bet)
    plot = _Plot(key, width, height, low, high * (1.04 if signed or bet is None else 1))
    plot.grid()
    slot = (width - plot.left - plot.right) / len(points)
    bar = min(slot * 0.68, 56)
    zero = plot.y(0)
    crowded = slot < 44
    for i, value in enumerate(values):
        x = plot.left + slot * (i + 0.5)
        y = plot.y(value)
        radius = min(4, abs(y - zero) / 2)
        sign = 1 if y <= zero else -1
        color = DECLINE if signed and value < 0 else Color.accent
        plot.parts.append(
            f'<path d="M{x - bar / 2:.1f} {zero:.1f}V{y + sign * radius:.1f}q0 {-sign * radius:.1f} {radius:.1f} {-sign * radius:.1f}'
            f'H{x + bar / 2 - radius:.1f}q{radius:.1f} 0 {radius:.1f} {sign * radius:.1f}V{zero:.1f}Z" fill="{color}"/>'
        )
        if not crowded or i == len(points) - 1:
            text = f"{round(value, 1) or 0:+.1f}" if signed else f"{value:.0f}" if value >= 10 else f"{value:.1f}"
            inside = not signed and bar >= 32 and zero - y > 30
            at = y + 18 if inside or sign < 0 else y - 7
            plot.parts.append(_text(x, at, text, "middle", True, on_bar=inside))
        if not crowded or (len(points) - 1 - i) % 2 == 0:
            plot.parts.append(_text(x, height - 8, labels[i], "middle"))
    if signed:
        plot.parts.append(
            f'<line x1="{plot.left}" x2="{width - plot.right}" y1="{zero:.1f}" y2="{zero:.1f}" stroke="{Color.text_faint}"/>'
        )
    if bet is not None:
        plot.bet(bet, bet_label)
    return plot.svg(name, summary)


def _change(key: str, now: float, before: float) -> str:
    """"up 0.2 points" or "down 8.0%"."""
    if key == "share":
        change, text = now - before, f"{abs(now - before):.1f} points"
    else:
        change = now / before - 1
        text = f"{abs(change):.0%}" if abs(change) >= 1 else f"{abs(change):.1%}"
    return "unchanged" if text.startswith("0.0") else f"{'up' if change > 0 else 'down'} {text}"


def _view(metric, period: str, points: Points) -> tuple[str, str, list[str]]:
    """Headline, note and one SVG per size."""
    key, tab, _, _, bet, bet_label = metric
    name = {"supply": "Supply", "share": "USDT and USDC", "ousd": "Open USD"}[key]
    unit = {"supply": "Billions of dollars", "share": "Share of all dollar stablecoins", "ousd": "Billions of dollars"}[key]

    if period == "daily":
        shown = points[-DAILY_POINTS:]
        days = (date.fromisoformat(shown[-1][0]) - date.fromisoformat(shown[0][0])).days
        verb = "are" if key == "share" else "is"
        title = f"{name} {verb} {_change(key, shown[-1][1], shown[0][1])} in {days} days"
        marks = {round(i * (len(shown) - 1) / 3) for i in range(4)}
        labels = {i: _day(shown[i][0]) for i in marks}
        svgs = [
            _line(key, shown, bet, bet_label, labels, size, title, EVENTS.get(key, ()))
            for size in SIZES
        ]
        return title, f"{unit}, one reading a day.", svgs

    length = 7 if period == "monthly" else 4
    ends = last_per_period(points, length)
    if period == "yearly":
        ends = [p for p in ends if p[0][:4] >= FIRST_YEAR]
        if len(ends) < 2:
            year = int(points[-1][0][:4]) + 1
            start = date.fromisoformat(points[0][0])
            return (
                f"The yearly view starts in {year}",
                f"{name} launched on {start:%B} {start.day}, {start.year}, so there is only one year so far.",
                [],
            )
        labels = [d[:4] for d, _ in ends]
        title = f"{name} in {labels[-1]} so far: {_change(key, ends[-1][1], ends[-2][1])}"
        note = f"{unit}, last day of each year. {labels[-1]} is the latest reading."
    else:
        if key == "supply":
            changes = [(b[0], b[1] - a[1]) for a, b in zip(ends, ends[1:])][-MONTHS:]
            labels = [_month(d) for d, _ in changes]
            value = changes[-1][1]
            title = f"Supply {'grew' if value >= 0 else 'shrank'} by ${abs(value):.1f}B in {_long_month(changes[-1][0])} so far"
            note = "Change in each month, billions of dollars. The last bar is the month so far."
            svgs = [_bars(key, changes, None, "", labels, size, title, signed=True) for size in SIZES]
            return title, note, svgs
        ends = ends[-MONTHS:]
        labels = [_month(d) for d, _ in ends]
        verb = "are" if key == "share" else "is"
        title = f"{name} {verb} {_change(key, ends[-1][1], ends[-2][1])} in {_long_month(ends[-1][0])} so far"
        note = f"{unit}, last day of each month. The last month is the latest reading."

    if key == "share":
        svgs = []
        for size in SIZES:
            step = 2 if size[0] == "narrow" and len(labels) > 6 else 1
            marks = {i: l for i, l in enumerate(labels) if (len(labels) - 1 - i) % step == 0}
            svgs.append(_line(key, ends, bet, bet_label, marks, size, title))
    else:
        svgs = [_bars(key, ends, bet, bet_label, labels, size, title) for size in SIZES]
    return title, note, svgs


def _long_month(iso: str) -> str:
    return f"{date.fromisoformat(iso):%B}"


def _tabs(group: str, legend: str, options) -> str:
    items = "".join(
        f'<label><input type="radio" name="pc-{group}" id="pc-{key}"{" checked" if i == 0 else ""}>'
        f"<span>{escape(label)}</span></label>"
        for i, (key, label) in enumerate(options)
    )
    return f'<fieldset><legend>{legend}</legend>{items}</fieldset>'


def _style() -> str:
    show = ",".join(
        f".pc:has(#pc-{m[0]}:checked):has(#pc-{p}:checked) .pc-{m[0]}-{p}"
        for m in METRICS
        for p, _ in PERIODS
    )
    return f"""<style>
.pc fieldset{{border:0;padding:0;margin:0;display:flex;flex-wrap:wrap;gap:4px;background:{Color.accent_soft};border-radius:12px;padding:4px;width:fit-content;max-width:100%}}
.pc legend,.pc input{{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}}
.pc label{{position:relative;cursor:pointer}}
.pc label span{{display:flex;align-items:center;min-height:44px;padding:0 14px;border-radius:9px;font-size:15px;font-weight:500;color:{Color.accent}}}
.pc input:checked+span{{background:{Color.accent};color:#fff}}
.pc input:focus-visible+span{{outline:2px solid {Color.accent};outline-offset:2px}}
.pc-bar{{display:flex;flex-wrap:wrap;gap:10px;justify-content:space-between}}
.pc-view{{display:none;margin-top:26px}}
.pc-view h3{{font-size:20px;line-height:1.3;margin:0;font-weight:700}}
.pc-view p{{font-size:14px;color:{Color.text_muted};margin:4px 0 12px}}
.pc svg{{display:block;width:100%;height:auto}}.pc .pc-narrow{{display:none}}
{show}{{display:block}}
@media(max-width:600px){{.pc .pc-wide{{display:none}}.pc .pc-narrow{{display:block}}.pc label span{{padding:0 11px;font-size:14px}}}}
</style>"""


def charts_html(daily: list[Day]) -> str:
    views = []
    for metric in METRICS:
        key, _, field, divisor, _, _ = metric
        points = [(d, v / divisor) for d, v in series(daily, field)]
        for period, _ in PERIODS:
            if len(points) < 2:
                title, note, svgs = "No data yet", "The first daily update will fill this in.", []
            else:
                title, note, svgs = _view(metric, period, points)
            views.append(
                f'<div class="pc-view pc-{key}-{period}"><h3>{escape(title)}</h3>'
                f'<p>{escape(note)}</p>{"".join(svgs)}</div>'
            )
    tabs = _tabs("metric", "Metric", [(m[0], m[1]) for m in METRICS]) + _tabs("period", "Period", PERIODS)
    return f'{_style()}<div class="pc"><div class="pc-bar">{tabs}</div>{"".join(views)}</div>'
