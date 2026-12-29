"""HTML sections for /projects/still-at-the-party.

Each function returns a string for rx.html(). Like the charts, everything is
computed at build time from data/party/, so nothing here needs State. Text that
comes from the JSON files is always escaped.
"""

from __future__ import annotations

from datetime import date
from html import escape

from ..data.party import STATE_LABELS, Day, Verdict, brier, evaluate, is_stale, series
from ..theme import Color
from .party_charts import DECLINE

COMPARED = ("nft_sales", "supply_12m", "payments_12m", "tokenized_assets")

BETS_POST = "/posts/stablecoins-in-2026-fewer-tickets-more-beer"
LONG_BETS_POST = "/posts/early-is-not-a-reason"


def long_date(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d:%B} {d.day}, {d.year}"


def short_date(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d:%b} {d.day}, {d.year}"


def _link(url: str | None, text: str) -> str:
    if not url or not url.startswith(("https://", "/")):
        return escape(text)
    return f'<a href="{escape(url)}">{escape(text)}</a>'


def _entry(manual: list[dict], key: str) -> dict | None:
    """The newest figure with this id."""
    found = [m for m in manual if m["id"] == key]
    return max(found, key=lambda m: m["period_end"]) if found else None


def money(value: float) -> str:
    if value >= 1e12:
        return f"${value / 1e12:.2f}".rstrip("0").rstrip(".") + "T"
    billions = value / 1e9
    if billions < 10:
        return f"${billions:.1f}B".replace(".0B", "B")
    return f"${billions:.1f}B" if billions % 1 >= 0.05 else f"${billions:.0f}B"


def style() -> str:
    return f"""<style>
.py{{color:{Color.text};line-height:1.55;font-size:16px}}
.py h2{{font-size:clamp(1.5rem,3.4vw,2rem);line-height:1.15;letter-spacing:-.015em;font-weight:700;margin:0}}
.py h3{{font-size:18px;line-height:1.3;font-weight:700;margin:0}}
.py p{{margin:0}}.py a{{color:{Color.accent};text-decoration:underline;text-underline-offset:2px}}
.py .lead{{color:{Color.text_muted};max-width:62ch;margin-top:10px}}
.py .note{{color:{Color.text_muted};font-size:14px;max-width:75ch;margin-top:16px}}
.py .late{{color:{DECLINE};font-weight:600;font-size:14px;margin-top:10px}}
.py-row{{display:grid;grid-template-columns:minmax(0,230px) minmax(0,1fr);gap:16px;align-items:center;padding:7px 0}}
.py-row b{{display:block;font-weight:600;line-height:1.3}}
.py small{{display:block;color:{Color.text_muted};font-size:13px;line-height:1.35}}
.py-plot{{position:relative;height:52px}}
.py-plot::before{{content:"";position:absolute;left:46%;top:-7px;bottom:-7px;width:1px;background:{Color.text_faint}}}
.py-plot i{{position:absolute;top:0;bottom:0}}
.py-plot span{{position:absolute;top:50%;transform:translateY(-50%);font-size:clamp(20px,3vw,28px);font-weight:700;letter-spacing:-.02em;white-space:nowrap}}
.py-top{{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:20px 40px;align-items:end}}
.py-score{{background:{Color.accent_soft};border-radius:12px;padding:16px 20px;max-width:340px}}
.py-score b{{display:block;font-size:30px;line-height:1.15;letter-spacing:-.02em}}
.py-score p{{font-size:14px;color:{Color.text_muted};margin-top:4px}}
.py ol{{list-style:none;padding:0;margin:26px 0 0}}
.py li{{display:grid;grid-template-columns:minmax(0,1.2fr) minmax(0,1.2fr) minmax(0,168px);gap:8px 32px;align-items:center;padding:20px 0;border-top:1px solid {Color.border}}}
.py li p{{color:{Color.text_muted};font-size:14px;margin-top:4px}}.py li p.due{{color:{Color.text}}}
.py-bar{{position:relative;height:14px;background:#ECEEF2;border-radius:4px;margin-top:24px}}
.py-bar i{{position:absolute;inset:0 auto 0 0;background:{Color.accent};border-radius:4px}}
.py-bar u{{position:absolute;top:-6px;bottom:-6px;width:3px;margin-left:-1px;background:{Color.text};box-shadow:0 0 0 2px {Color.bg}}}
.py-bar em{{position:absolute;bottom:22px;font-style:normal;font-weight:600;font-size:13px;line-height:1.2;white-space:nowrap;transform:translateX(-50%)}}
.py-bar em.r{{transform:translateX(-100%)}}
.py-bar+p{{margin-top:9px!important}}
.py-now{{justify-self:end;text-align:right}}.py-now b{{display:block;font-size:24px;letter-spacing:-.02em;line-height:1.15}}.py-now small{{margin-top:3px}}
.py-chip{{display:inline-block;border-radius:999px;font-size:13px;font-weight:600;padding:3px 11px;margin-top:7px;background:{Color.accent_soft};color:{Color.accent}}}
.py-chip.holding{{background:#E3F4EA;color:#14673A}}.py-chip.waiting,.py-chip.void{{background:#F0F1F4;color:#4A4E59}}
.py-chip.looks_won,.py-chip.looks_lost{{background:#FDF1E3;color:#7A3A06}}
.py-chip.won{{background:#14673A;color:#fff}}.py-chip.lost{{background:{DECLINE};color:#fff}}
.py-far{{background:{Color.accent};color:#fff;border-radius:20px;padding:clamp(28px,5vw,52px) clamp(20px,4vw,44px)}}
.py-far a{{color:#fff}}.py-far .q{{font-size:clamp(1.4rem,3.4vw,2.1rem);line-height:1.2;font-weight:600;letter-spacing:-.015em;max-width:24em;text-wrap:balance}}
.py-far .by{{color:#CDD8F5;font-size:15px;margin-top:12px}}
.py-far>div{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:28px;margin-top:36px}}
.py-far>div>div{{border-top:1px solid #6D84C4;padding-top:16px}}.py-far>div p{{color:#DBE3F8;font-size:15px;margin-top:8px}}
.py-two{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:clamp(28px,5vw,56px);margin-top:28px}}
.py-two h3{{margin-bottom:14px}}.py-hb{{margin-bottom:14px;font-size:15px}}.py-hb b{{float:right;padding-left:10px}}
.py-hb div{{clear:both;height:22px;background:#ECEEF2;border-radius:4px;position:relative;top:5px}}.py-hb i{{position:absolute;top:0;bottom:0;background:{Color.accent};border-radius:4px}}
.py table{{width:100%;border-collapse:collapse;margin-top:36px;font-size:15px}}
.py th{{text-align:left;color:{Color.text_muted};font-weight:500;font-size:14px}}
.py th,.py td{{padding:12px 16px 12px 0;border-bottom:1px solid {Color.border};vertical-align:top}}.py td:first-child{{font-weight:600}}
@media(max-width:760px){{.py-top,.py li,.py-far>div,.py-two{{grid-template-columns:minmax(0,1fr)}}.py-score{{max-width:none}}
.py-now{{justify-self:start;text-align:left;display:flex;flex-wrap:wrap;gap:4px 12px;align-items:center}}.py-chip,.py-now small{{margin:0}}
.py thead{{display:none}}.py tr{{display:grid;padding:12px 0;border-bottom:1px solid {Color.border}}}.py td{{border:0;padding:2px 0}}
.py td:not(:first-child)::before{{content:attr(data-l) ": ";color:{Color.text_muted}}}}}
@media(max-width:560px){{.py-row{{grid-template-columns:minmax(0,1fr);gap:5px;padding:9px 0}}.py-plot{{height:38px}}.py-plot::before{{top:0;bottom:0}}}}
</style>"""


def comparison_html(manual: list[dict]) -> str:
    """What grew and what shrank, as bars on both sides of zero."""
    rows = []
    for entry in (_entry(manual, key) for key in COMPARED):
        if entry is None:
            continue
        change = entry["change_pct"]
        width = min(abs(change), 100) / 2  # 100% change fills half the plot
        if change < 0:
            bar = f'<i style="right:54%;width:{min(width, 46):g}%;background:{DECLINE};border-radius:4px 0 0 4px"></i>'
            label = '<span style="left:47.5%">'
        else:
            bar = f'<i style="left:46%;width:{width:g}%;background:{Color.accent};border-radius:0 4px 4px 0"></i>'
            inside = width > 34
            label = (
                f'<span style="right:{54 - width + 1.5:g}%;color:#fff">'
                if inside
                else f'<span style="left:{46 + width + 1.5:g}%">'
            )
        rows.append(
            f'<div class="py-row"><div><b>{escape(entry["label"])}</b>'
            f'<small>{escape(entry["period"])}. {_link(entry["url"], entry["source"])}</small></div>'
            f'<div class="py-plot">{bar}{label}{change:+d}%</span></div></div>'
        )
    # A second-level heading that keeps the size of a third-level one.
    look = "font-size:18px;line-height:1.3;letter-spacing:normal;margin-bottom:14px"
    return f'<div class="py"><h2 style="{look}">What stayed and what left in 2026</h2>{"".join(rows)}</div>'


def charts_intro_html(daily: list[Day], today: date) -> str:
    return (
        '<div class="py"><h2>The numbers today</h2>'
        '<p class="lead">Redrawn every morning, titles included. The dashed line is my bet.</p>'
        f"{_late(daily, today)}</div>"
    )


def charts_note_html(daily: list[Day]) -> str:
    as_of = f", as of {long_date(daily[-1].date)}" if daily else ""
    return (
        '<div class="py"><p class="note">Source: '
        f'<a href="https://defillama.com/stablecoins">DefiLlama</a>, dollar-pegged stablecoins{as_of}. '
        "Payments are not here because Allium publishes them in reports, not every day. "
        "DefiLlama now puts the May 2026 supply peak at $312.3B. The post that set the bet "
        "said $310B, so the line stays at $310B.</p></div>"
    )


def _late(daily: list[Day], today: date) -> str:
    if not daily or not is_stale(daily, today):
        return ""
    return f'<p class="late">Data delayed since {long_date(daily[-1].date)}</p>'


def _progress(bet: dict, verdict: Verdict, today: date) -> tuple[str, str, float, float, str]:
    """Value shown, note, bar fill %, line position %, line label."""
    state, value, target = verdict.state, verdict.value, bet["target"]
    if bet["rule"] == "manual_event":
        start, end = date.fromisoformat(bet["made_on"]), date.fromisoformat(bet["deadline"])
        total, passed = (end - start).days, (today - start).days
        left = total - passed
        shown = {"won": "Yes", "lost": "No"}.get(state) or (
            f"{left} days left" if left > 1
            else "1 day left" if left == 1
            else "Last day" if left == 0
            else "Time's up"
        )
        note = f"Time since the bet was made, {start:%B} {start.day}."
        return shown, note, min(max(passed / total, 0), 1) * 94, 94, f"{end:%B} {end.day}"

    if value is None:
        return "No data", "", 0, 88, ""
    share = bet["metric"] == "top2_share"
    shown = f"{value:.1f}%" if share else money(value)
    label = f"{target:g}%" if share else money(target)
    scale = 100 if share else max(target * 1.12, value * 1.05)

    if share:
        gap = value - target
        note = f"{abs(gap):.1f} points {'of room' if gap > 0 else 'short'}."
    elif value >= target:
        note = f"{value / target - 1:.1%} past the line."
    elif bet["rule"] == "manual_value" and state == "not_there_yet":
        note = f"About {_whole(value / 12)} a month now. It takes about {_whole(target / 12)}."
    elif target / value >= 2:
        note = f"Needs to grow {target / value:.1f} times."
    else:
        note = f"Needs {_small_percent(target / value - 1)} more."
    return shown, note, min(value / scale, 1) * 100, target / scale * 100, label


def _small_percent(share: float) -> str:
    """A gap that is still open never rounds to "0%"."""
    if share < 0.001:
        return "less than 0.1%"
    return f"{share:.1%}" if share < 0.01 else f"{share:.0%}"


def _whole(value: float) -> str:
    return f"${value / 1e9:.0f}B"


def _bet_html(bet: dict, verdict: Verdict, today: date) -> str:
    state = verdict.state
    shown, note, fill, line, label = _progress(bet, verdict, today)
    final = state in ("won", "lost", "void")
    due = f"Decided by {short_date(bet['deadline'])}."
    if bet["probability"] is not None:
        due += f" My odds: {bet['probability']:.0%}"
    when = "As of " + short_date(verdict.as_of or today.isoformat())
    if final and bet["resolved_on"]:
        when = "Decided " + short_date(bet["resolved_on"])
    elif bet["rule"] == "manual_value" and verdict.as_of:
        end = date.fromisoformat(verdict.as_of)
        when = f"12 months to {end:%b} {end.year}"
    if final and bet["evidence_url"]:
        note = f'{escape(note)} {_link(bet["evidence_url"], "See the evidence")}'
    else:
        note = escape(note)
    right = line > 84
    return (
        f'<li><div><h3>{escape(bet["title"])}</h3><p>{escape(bet["claim"])}</p><p class="due">{due}</p></div>'
        f'<div><div class="py-bar"><i style="width:{fill:.1f}%"></i><u style="left:{line:.1f}%"></u>'
        f'<em class="{"r" if right else ""}" style="left:{line + (1 if right else 0):.1f}%">{escape(label)}</em></div>'
        f"<p>{note}</p></div>"
        f'<div class="py-now"><b>{escape(shown)}</b><small>{when}</small>'
        f'<span class="py-chip {state}">{escape(STATE_LABELS[state])}</span></div></li>'
    )


def _score_html(bets: list[dict]) -> str:
    decided = [b for b in bets if b["outcome"] in ("won", "lost")]
    if not decided:
        upcoming = min(b["deadline"] for b in bets)
        return f"<b>0 of {len(bets)} decided</b><p>The first deadline is {long_date(upcoming)}.</p>"
    won = sum(b["outcome"] == "won" for b in decided)
    score = brier(bets)
    text = (
        f"Brier score: {score:.2f}. Lower is better. Always saying 50% scores 0.25."
        if score is not None
        else f"{len(bets) - len(decided)} still open."
    )
    return f"<b>{won} of {len(decided)} won</b><p>{text}</p>"


def bets_html(bets: list[dict], daily: list[Day], manual: list[dict], today: date) -> str:
    rows = "".join(_bet_html(b, evaluate(b, daily, manual, today), today) for b in bets)
    locked = all(b["probability"] is not None for b in bets)
    promise = " Claims, deadlines and odds never change." if locked else " Claims and deadlines never change."
    return (
        '<div class="py"><div class="py-top"><div><h2>My five bets for 2027</h2>'
        '<p class="lead">Blue is the latest value. The black mark is the line I drew in '
        f'<a href="{BETS_POST}">Fewer Tickets, More Beer</a>.{promise}</p>{_late(daily, today)}</div>'
        f'<div class="py-score">{_score_html(bets)}</div></div><ol>{rows}</ol></div>'
    )


def long_bets_html(manual: list[dict]) -> str:
    payments, tokenized = _entry(manual, "payments_12m"), _entry(manual, "tokenized_assets")

    def latest(entry: dict | None) -> str:
        if entry is None:
            return ""
        verb = "up" if entry["change_pct"] >= 0 else "down"
        return f'Latest: {verb} {abs(entry["change_pct"])}% ({escape(entry["period"])}). '

    return (
        '<div class="py"><div class="py-far">'
        '<p class="q">“If stablecoin payments stop growing before then, I was wrong, and I\'ll say so here.”</p>'
        f'<p class="by">My rule for 2030, from <a href="{LONG_BETS_POST}">Early Is Not a Reason</a></p><div>'
        "<div><h3>AI money cools down</h3><p>AI gets a smaller share of venture capital in 2030 than the 70% it got in 2026.</p></div>"
        f"<div><h3>Payments keep growing</h3><p>{latest(payments)}Most people who use them won't notice.</p></div>"
        f"<div><h3>RWAs get there, but later</h3><p>{latest(tokenized)}More stocks and products get tokenized, from a small base.</p></div>"
        "</div></div></div>"
    )


def confidence_html(manual: list[dict], daily: list[Day]) -> str:
    surveys = "".join(
        f'<div class="py-hb"><b>{e["value"]:g}%</b>{escape(e["label"])} ({_link(e["url"], e["source"])})'
        f'<div><i style="left:0;width:{max(e["value"], 0.8):g}%"></i></div></div>'
        for key in ("companies_ey", "companies_afp")
        if (e := _entry(manual, key))
    )
    span = ""
    if r := _entry(manual, "payments_range"):
        top = 600e9
        span = (
            "<div><h3>Even one source gives a range for payments</h3>"
            f'<div class="py-hb"><b>{money(r["low"])} to {money(r["high"])}</b>{escape(r["period"])} ({_link(r["url"], r["source"])})'
            f'<div><i style="left:{r["low"] / top:.1%};width:{(r["high"] - r["low"]) / top:.1%}"></i></div></div>'
            '<p class="note" style="margin-top:10px">Bar runs from $0 to $600B.</p></div>'
        )
    return (
        '<div class="py"><h2>How sure can we be?</h2>'
        '<p class="lead">Counting tokens is easy. Counting people and payments is not.</p>'
        f'<div class="py-two"><div><h3>Two surveys, two very different answers on companies</h3>{surveys}</div>{span}</div>'
        f"{_sources_html(manual, daily)}</div>"
    )


def _sources_html(manual: list[dict], daily: list[Day]) -> str:
    labels = ("Number", "Source", "Period", "Updated", "Confidence")
    rows = [
        (
            "Supply, USDT and USDC share, Open USD",
            '<a href="https://defillama.com/stablecoins">DefiLlama</a>',
            short_date(daily[-1].date) if daily else "No data yet",
            "Every day, automatic",
            "High. Counted on public blockchains.",
        )
    ]
    for key in ("payments_12m", "tokenized_assets", "nft_sales", "companies_ey", "companies_afp"):
        if e := _entry(manual, key):
            name = f'Companies: {e["label"][0].lower()}{e["label"][1:]}' if key.startswith("companies") else e["label"]
            rows.append(
                (
                    escape(name),
                    _link(e["url"], e["source"]),
                    escape(e["period"]),
                    "By hand",
                    escape(f'{e["confidence"].capitalize()}. {e["confidence_reason"]}'),
                )
            )
    head = "".join(f"<th>{label}</th>" for label in labels)
    body = "".join(
        "<tr>" + "".join(f'<td data-l="{l}">{cell}</td>' for l, cell in zip(labels, row)) + "</tr>"
        for row in rows
    )
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"
