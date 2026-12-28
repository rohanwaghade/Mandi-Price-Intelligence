"""Mandi Price Intelligence — Sell, Hold, or Move? (Streamlit skeleton)

Reads dashboard/dashboard_data.json, which etl/run_analytics.py refreshes
after every pull, so the app always shows the latest pull date only.

Run from the repo root:
    streamlit run app/streamlit_app.py

The decision engine is deliberately a stub: with fewer than 5 pull days
there is not enough history for a defensible Sell/Hold/Move call, so the
app shows the price gaps a farmer would act on and labels the signal
indicative only. Forecasting + the real decision rules land once several
pulls of history exist.
"""

import json
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "etl"))
from momentum import sell_hold_move
from net_realisation import break_even_modal, compare_markets, net_price

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = REPO_ROOT / "dashboard" / "dashboard_data.json"

MIN_PULL_DAYS_FOR_DECISION = 5


@st.cache_data
def load_data() -> dict:
    return json.loads(DATA_PATH.read_text(encoding="utf-8"))


def indicative_signal(gap_pct: float, pull_days: int) -> str:
    """Placeholder signal from the gap to the Maharashtra median.

    Not a recommendation: transport, commission, quality and storage
    costs are not modelled yet, and momentum needs more pull history.
    """
    if pull_days < MIN_PULL_DAYS_FOR_DECISION:
        return (
            f"Not enough history for a Sell/Hold/Move call yet "
            f"({pull_days} pull day(s); need {MIN_PULL_DAYS_FOR_DECISION}+). "
            "Use the price gaps below as information only."
        )
    if gap_pct >= 10:
        return "Indicative: SELL here — well above the state median."
    if gap_pct <= -10:
        return "Indicative: MOVE — well below the state median; check the best market net of transport."
    return "Indicative: HOLD/SELL — close to the state median; costs decide."


def main() -> None:
    st.set_page_config(page_title="Mandi Price Intelligence", page_icon="🧅")
    data = load_data()

    st.title("🧅 Mandi Price Intelligence")
    st.caption(
        f"Sell, Hold, or Move? · Data as of {data['as_of']} · "
        f"{data['pull_days']} pull day(s) · Prices ₹/quintal, hero-clean rows only"
    )

    crops = {
        "Onion": data["onion"],
        "Tomato": data["tomato"],
        "Soybean": data["soybean"],
    }
    crop_name = st.selectbox("Crop", list(crops))
    crop = crops[crop_name]
    rows = crop.get("rows") or []
    if not rows:
        st.warning(f"No hero-clean {crop_name} rows on {data['as_of']}.")
        return

    markets = sorted({r["market_name"] for r in rows})
    market = st.selectbox("Your mandi", markets)
    quantity = st.number_input("Quantity (quintals)", min_value=1.0, value=10.0, step=1.0)

    market_rows = [r for r in rows if r["market_name"] == market]
    # A market can report several varieties; show the best-paying one and
    # list the rest so varieties are never silently merged.
    chosen = max(market_rows, key=lambda r: r["modal_price"])
    median = crop["median_modal"]
    best = crop["best"]
    gap = chosen["modal_price"] - median
    gap_pct = 100.0 * gap / median if median else 0.0

    col1, col2, col3 = st.columns(3)
    col1.metric(f"{market} modal", f"₹{chosen['modal_price']:,.0f}/q",
                f"{chosen['variety']} variety")
    col2.metric("Maharashtra median", f"₹{median:,.0f}/q",
                f"{crop['markets_reporting']} markets reporting")
    col3.metric("Gap to median", f"₹{gap:+,.0f}/q", f"{gap_pct:+.1f}%")

    if len(market_rows) > 1:
        st.write("Other varieties at this mandi (never merged):")
        st.table([
            {"Variety": r["variety"], "Min ₹/q": r["min_price"],
             "Modal ₹/q": r["modal_price"], "Max ₹/q": r["max_price"]}
            for r in sorted(market_rows, key=lambda r: -r["modal_price"])
        ])

    st.subheader("What your load is worth")
    here_value = chosen["modal_price"] * quantity
    best_value = best["modal_price"] * quantity
    st.write(
        f"At {market}: **₹{here_value:,.0f}** for {quantity:g} quintals. "
        f"Best reported market is **{best['market_name']}** at "
        f"₹{best['modal_price']:,.0f}/q (**₹{best_value:,.0f}**, "
        f"₹{best_value - here_value:+,.0f} before transport/commission)."
    )

    st.subheader("Net realisation — does moving actually pay?")
    st.caption(
        "Cost defaults below are illustrative placeholders — replace them "
        "with your own transport, commission and deduction figures."
    )
    other_market = st.selectbox(
        "Compare with mandi",
        [m for m in markets if m != market] or markets,
    )
    other_rows = [r for r in rows if r["market_name"] == other_market]
    other = max(other_rows, key=lambda r: r["modal_price"])
    transport = st.number_input(
        "Transport to other mandi (₹/quintal)", min_value=0.0, value=150.0, step=10.0)
    commission = st.number_input(
        "Commission (%)", min_value=0.0, max_value=20.0, value=2.0, step=0.5)
    deduction = st.number_input(
        "Moisture/quality deduction at other mandi (%)",
        min_value=0.0, max_value=50.0, value=0.0, step=0.5)
    local_net = net_price(chosen["modal_price"], commission_pct=commission)
    other_net = net_price(
        other["modal_price"], transport_rs_per_quintal=transport,
        commission_pct=commission, deduction_pct=deduction)
    verdict = compare_markets(local_net, other_net, quantity_quintals=quantity)
    needed = break_even_modal(
        local_net["net_rs_per_quintal"], transport_rs_per_quintal=transport,
        commission_pct=commission, deduction_pct=deduction)
    ncol1, ncol2, ncol3 = st.columns(3)
    ncol1.metric(f"{market} net", f"₹{local_net['net_rs_per_quintal']:,.0f}/q")
    ncol2.metric(f"{other_market} net", f"₹{other_net['net_rs_per_quintal']:,.0f}/q",
                 f"modal ₹{other['modal_price']:,.0f}/q")
    ncol3.metric("Gain from moving", f"₹{verdict['gain_total_rs']:+,.0f}",
                 f"{verdict['gain_rs_per_quintal']:+,.0f} ₹/q · {verdict['verdict']}")
    st.write(
        f"Break-even: **{other_market}** must pay at least "
        f"**₹{needed:,.0f}/q** modal to match selling at {market} "
        f"after these costs. It currently pays ₹{other['modal_price']:,.0f}/q."
    )

    st.subheader("Sell, Hold, or Move?")
    signal = sell_hold_move(
        gap_pct,
        data.get("momentum", {}).get(crop_name.lower(), {}),
        net_gain_rs_per_quintal=verdict["gain_rs_per_quintal"],
    )
    st.info(f"{signal['signal']}: {signal['reason']} "
            "(Indicative decision support, not advice.)")

    coverage = data["focus_coverage"]
    st.caption(
        f"Focus mandis reported: {', '.join(coverage['reported'])} "
        f"({len(coverage['reported'])}/{coverage['of']}). "
        f"Missing: {', '.join(coverage['missing']) or 'none'}. "
        f"Momentum/volatility: {data['momentum_volatility']}. "
        "This feed has no arrivals quantity."
    )


if __name__ == "__main__":
    main()
