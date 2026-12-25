from math import ceil
from pathlib import Path
from datetime import timedelta
import re

import pandas as pd
import streamlit as st
import altair as alt
from groq import Groq


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Zippto | Night Owl",
    page_icon="🌙",
    layout="wide"
)


# ==========================================
# LOAD DATA
# ==========================================

base = Path(__file__).parent

data = pd.read_csv(
    base / "daily.csv",
    parse_dates=["date"]
)

ab = pd.read_csv(
    base / "experiment.csv",
    index_col=0
)

hourly_data = pd.read_csv(
    base.parent / "reports" / "hourly_profitability.csv"
)


# ==========================================
# DASHBOARD DESIGN
# ==========================================

st.markdown(
    """
    <style>

    .block-container {
        padding-top: 3.8rem;
        max-width: 1400px;
    }

    [data-testid="stMetric"] {
        background: #172441;
        color: white;
        padding: 14px 18px;
        border-radius: 14px;
    }

    [data-testid="stMetricValue"],
    [data-testid="stMetricValue"] * {
        color: white !important;
    }

    [data-testid="stMetricLabel"] p {
        color: #bad0fa;
    }

    [data-testid="stChatMessage"] {
        border: 1px solid #475569;
        border-radius: 14px;
        padding: 15px;
        margin-bottom: 12px;
    }

    </style>
    """,
    unsafe_allow_html=True
)


# ==========================================
# HEADER
# ==========================================

st.caption(
    "ZIPPTO / OPERATIONS • 28 SEP – 22 NOV 2026 • IST"
)

st.title("Night Owl")


# ==========================================
# GLOBAL FILTERS
# ==========================================

l, r = st.columns(2)

city = l.selectbox(
    "Market",
    ["All cities"] + sorted(data.city.unique())
)

lo = data.date.min().date()
hi = data.date.max().date()

dates = r.date_input(
    "Order dates",
    (lo, hi),
    min_value=lo,
    max_value=hi,
    format="DD/MM/YYYY"
)

st.caption(
    "Filters apply to delivery economics, the simulator, "
    "forecasting and Ask Night Owl. "
    "The experiment and hourly report use all cities and dates."
)


# ==========================================
# COMMON FUNCTIONS
# ==========================================

def totals(frame, key):

    result = frame.groupby(key)[
        ["orders", "gmv", "net", "ontime", "margin"]
    ].sum()

    result["per_order"] = (
        result["margin"] /
        result["orders"].where(result["orders"] > 0)
    )

    return result.reset_index()


def calculate_simulation(orders, margin, extra_fee):

    orders = int(orders)

    current_margin = margin / orders

    additional_revenue = orders * extra_fee

    new_total = margin + additional_revenue

    new_margin = new_total / orders

    break_even = max(0, -current_margin)

    minimum_fee = ceil(break_even)

    return {
        "orders": orders,
        "current_margin": current_margin,
        "current_total": margin,
        "additional_revenue": additional_revenue,
        "new_total": new_total,
        "new_margin": new_margin,
        "break_even": break_even,
        "minimum_fee": minimum_fee
    }


# ==========================================
# FILTERED DATA CALCULATIONS
# ==========================================

valid = False
estimate = None
mae = None
next_date = None
fee = 0

if len(dates) == 2:

    df = data[
        data.date.dt.date.between(*dates)
    ].copy()

    if city != "All cities":

        df = df[df.city == city]

    if not df.empty:

        g = totals(
            df, "period"
        ).set_index("period")

        if (
            "Night" in g.index
            and "Day" in g.index
            and g.loc["Night", "orders"] > 0
            and g.loc["Day", "orders"] > 0
        ):

            valid = True

            n = g.loc["Night"]
            d = g.loc["Day"]

            night = df[
                df.period == "Night"
            ]

            cities = totals(night, "city")

            cities = cities[
                cities.orders > 0
            ].sort_values("per_order")

            worst = cities.iloc[0]

            daily_orders = (
                night.groupby("date")["orders"]
                .sum()
                .sort_index()
            )

            calendar = pd.date_range(
                dates[0],
                dates[1],
                name="date"
            )

            daily_orders = daily_orders.reindex(
                calendar
            )

            moving_average = (
                daily_orders.rolling(7).mean()
            )

            predicted = moving_average.shift(1)

            errors = (
                daily_orders - predicted
            ).abs().dropna()

            if (
                len(daily_orders) >= 7
                and not daily_orders.isna().any()
            ):

                estimate = moving_average.iloc[-1]

                next_date = (
                    dates[1] + timedelta(days=1)
                )

                if len(errors) > 0:

                    mae = errors.mean()


# ==========================================
# A/B TEST CALCULATIONS
# ==========================================

f = ab.loc["free_delivery"]

c = ab.loc["control"]

diff = f["mean"] - c["mean"]

lift = diff / c["mean"]

error = 1.96 * (
    f["var"] / f["size"] +
    c["var"] / c["size"]
) ** 0.5


# ==========================================
# HOURLY CALCULATIONS
# ==========================================

peak = hourly_data.loc[
    hourly_data["total_orders"].idxmax()
]

profit = hourly_data.loc[
    hourly_data["total_margin"].idxmax()
]

loss = hourly_data.loc[
    hourly_data["total_margin"].idxmin()
]

worst_unit = hourly_data.loc[
    hourly_data["margin_per_order"].idxmin()
]

night_hours = hourly_data[
    hourly_data["hour"].between(0, 3)
]

day_hours = hourly_data[
    ~hourly_data["hour"].between(0, 3)
]

night_cost = (
    night_hours.total_cost.sum() /
    night_hours.total_orders.sum()
)

day_cost = (
    day_hours.total_cost.sum() /
    day_hours.total_orders.sum()
)

night_revenue = (
    night_hours.total_revenue.sum() /
    night_hours.total_orders.sum()
)

day_revenue = (
    day_hours.total_revenue.sum() /
    day_hours.total_orders.sum()
)


# ==========================================
# DASHBOARD TABS
# ==========================================

ops, test, sim, forecast, hourly, chatbot = st.tabs(
    [
        "Delivery economics",
        "Free delivery experiment",
        "Profit Recovery Simulator",
        "Demand Forecasting",
        "Hourly Profitability",
        "Ask Night Owl 🤖"
    ]
)


# ==========================================
# TAB 1 - DELIVERY ECONOMICS
# ==========================================

with ops:

    if not valid:

        st.info(
            "Choose a complete date range "
            "with day and night orders."
        )

    else:

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Night orders",
            f"{n.orders:,.0f}"
        )

        col2.metric(
            "Night share",
            f"{n.orders/g.orders.sum():.2%}"
        )

        col3.metric(
            "Night margin / order",
            f"₹{n.per_order:.2f}"
        )

        col4.metric(
            "Day margin / order",
            f"₹{d.per_order:.2f}"
        )

        if city == "All cities":

            st.write(
                f"**{worst.city}** has the lowest "
                f"night margin at "
                f"**₹{worst.per_order:.2f} per order**."
            )

        st.write(
            f"Night orders average "
            f"**₹{n.gmv/n.orders:.2f}** versus "
            f"**₹{d.gmv/d.orders:.2f}** by day."
        )

        a, b = st.columns([3, 2])

        with a:

            st.subheader(
                "Daily contribution per order"
            )

            trend = totals(
                df, ["date", "period"]
            )

            line = alt.Chart(
                trend
            ).mark_line(
                point=True
            ).encode(

                x=alt.X(
                    "date:T",
                    title=None,
                    axis=alt.Axis(format="%d %b")
                ),

                y=alt.Y(
                    "per_order:Q",
                    title="₹ / order",
                    scale=alt.Scale(zero=True)
                ),

                color=alt.Color(
                    "period:N",
                    scale=alt.Scale(
                        domain=["Day", "Night"],
                        range=["#058577", "#7554d9"]
                    ),
                    legend=alt.Legend(
                        title=None,
                        orient="top"
                    )
                ),

                tooltip=[
                    "date:T",
                    "period",
                    "orders",
                    alt.Tooltip(
                        "per_order:Q",
                        format=".2f"
                    )
                ]

            ).properties(height=240)

            st.altair_chart(
                line,
                width="stretch"
            )

        with b:

            st.subheader("Night margin by city")

            bar = alt.Chart(
                cities
            ).mark_bar(
                size=28
            ).encode(

                y=alt.Y(
                    "city:N",
                    sort="x",
                    title=None
                ),

                x=alt.X(
                    "per_order:Q",
                    title="₹ / order"
                ),

                color=alt.condition(
                    "datum.per_order < 0",
                    alt.value("#EF4444"),
                    alt.value("#10B981")
                ),

                tooltip=[
                    "city",
                    "orders",
                    alt.Tooltip(
                        "per_order:Q",
                        format=".2f"
                    )
                ]

            ).properties(height=240)

            st.altair_chart(
                bar,
                width="stretch"
            )

        st.subheader("Service and basket size")

        comparison = pd.DataFrame({

            "Orders": g.orders,

            "Net GMV":
                g.net.map("₹{:,.2f}".format),

            "Average order":
                (g.gmv / g.orders).map(
                    "₹{:.2f}".format
                ),

            "On time":
                (g.ontime / g.orders).map(
                    "{:.2%}".format
                ),

            "Refunds / GMV":
                ((g.gmv - g.net) / g.gmv).map(
                    "{:.2%}".format
                ),

            "Total contribution":
                g.margin.map("₹{:,.2f}".format)

        })

        st.table(comparison)

        st.caption(
            "Night covers midnight to before 4 AM IST. "
            "Contribution uses 22% of (GMV − discount) "
            "plus delivery fees, less rider, packaging "
            "and enabled night store costs. Refunds "
            "reduce net GMV and are reported "
            "separately from contribution."
        )

        st.download_button(
            "Download selected daily data",
            df.to_csv(index=False),
            "zippto_selection.csv",
            mime="text/csv"
        )


# ==========================================
# TAB 2 - FREE DELIVERY EXPERIMENT
# ==========================================

with test:

    st.subheader(
        "Did free delivery increase night orders?"
    )

    st.caption(
        "Full launch period · All cities · "
        "Includes users with zero orders."
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Control orders / user",
        f"{c['mean']:.4f}"
    )

    col2.metric(
        "Free delivery orders / user",
        f"{f['mean']:.4f}"
    )

    col3.metric(
        "Relative lift",
        f"{lift:+.3%}"
    )

    st.write(
        f"Free delivery users placed "
        f"**{diff*100:.2f} extra night orders "
        f"per 100 assigned users**."
    )

    st.write(
        f"The approximate 95% confidence interval "
        f"is {(diff-error)*100:.2f} to "
        f"{(diff+error)*100:.2f} extra orders "
        f"per 100 users."
    )

    show = ab[
        ["size", "sum", "buyers"]
    ].copy()

    show.columns = [
        "Assigned users",
        "Night orders",
        "Night buyers"
    ]

    show["Buyer share"] = (
        ab.buyers / ab["size"]
    ).map("{:.2%}".format)

    show = show.rename(
        index={
            "control": "Control",
            "free_delivery": "Free delivery"
        }
    )

    st.table(show)

    if diff - error > 0:

        st.success(
            "The increase in night orders is "
            "statistically significant under "
            "the stated assumptions."
        )

    elif diff + error < 0:

        st.warning(
            "The experiment indicates a decrease "
            "in night order frequency."
        )

    else:

        st.info(
            "The confidence interval includes zero. "
            "The result is inconclusive."
        )

    st.info(
        "Before expanding free delivery, compare "
        "contribution per assigned user across groups, "
        "including the delivery fees waived."
    )

    st.caption(
        "The interval uses independent user counts "
        "and a large-sample normal approximation. "
        "Relative lift measures orders per assigned user."
    )


# ==========================================
# TAB 3 - PROFIT RECOVERY SIMULATOR
# ==========================================

with sim:

    st.subheader("Profit Recovery Simulator")

    if not valid:

        st.info(
            "Select a complete date range."
        )

    else:

        st.write(
            f"**{city}** · "
            f"{dates[0]:%d %b} to "
            f"{dates[1]:%d %b %Y} · "
            f"{n.orders:,.0f} night orders"
        )

        st.caption(
            "Assumes every night order pays "
            "the extra fee. Order volume, "
            "discounts and costs stay unchanged."
        )

        fee = st.slider(
            "Extra delivery fee (₹ per night order)",
            0,
            100,
            0
        )

        result = calculate_simulation(
            n.orders,
            n.margin,
            fee
        )

        current_margin = result["current_margin"]

        new_margin = result["new_margin"]

        break_even = result["break_even"]

        min_fee = result["minimum_fee"]

        simulated_total = result["new_total"]

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Current margin / order",
            f"₹{current_margin:.2f}"
        )

        col2.metric(
            "New margin / order",
            f"₹{new_margin:.2f}"
        )

        col3.metric(
            "Extra fee / order",
            f"₹{fee}"
        )

        col4, col5 = st.columns(2)

        col4.metric(
            "Additional fee collection",
            f"₹{result['additional_revenue']:,.2f}"
        )

        col5.metric(
            "Simulated total contribution",
            f"₹{simulated_total:,.2f}"
        )

        if round(simulated_total, 2) == 0:

            st.info("Break-even reached.")

        elif simulated_total > 0:

            st.success(
                f"Positive contribution of "
                f"₹{simulated_total:,.2f}."
            )

        else:

            st.warning(
                f"₹{abs(simulated_total):,.2f} "
                f"still to recover."
            )

        left, right = st.columns([3, 2])

        with left:

            st.subheader(
                "Current vs simulated margin"
            )

            comparison_data = pd.DataFrame({

                "Scenario": [
                    "Current",
                    "Simulated"
                ],

                "Margin": [
                    current_margin,
                    new_margin
                ]

            })

            bars = alt.Chart(
                comparison_data
            ).mark_bar(
                size=38
            ).encode(

                y=alt.Y(
                    "Scenario:N",
                    title=None,
                    sort=["Current", "Simulated"]
                ),

                x=alt.X(
                    "Margin:Q",
                    title="Contribution per night order (₹)",
                    scale=alt.Scale(zero=True)
                ),

                color=alt.condition(
                    "datum.Margin < 0",
                    alt.value("#EF4444"),
                    alt.value("#10B981")
                ),

                tooltip=[
                    "Scenario:N",
                    alt.Tooltip(
                        "Margin:Q",
                        format=".2f"
                    )
                ]

            )

            zero = alt.Chart(
                pd.DataFrame({"zero": [0]})
            ).mark_rule(
                color="#949eae"
            ).encode(
                x="zero:Q"
            )

            st.altair_chart(
                (bars + zero).properties(height=175),
                width="stretch"
            )

        with right:

            st.subheader("Break-even")

            st.metric(
                "Approximate break-even extra fee",
                f"₹{break_even:.2f}"
            )

            st.metric(
                "Minimum whole-rupee fee",
                f"₹{min_fee}"
            )

            if min_fee > 100:

                st.warning(
                    "Required fee exceeds slider range."
                )

        st.subheader(
            "Which cities cover their costs?"
        )

        impact = cities[
            ["city", "orders", "per_order", "margin"]
        ].copy()

        impact["after"] = (
            impact.per_order + fee
        )

        impact["minimum"] = (
            impact.per_order.apply(
                lambda value: ceil(max(0, -value))
            )
        )

        impact["total_after"] = (
            impact.margin + impact.orders * fee
        )

        st.table(

            pd.DataFrame({

                "City":
                    impact.city,

                "Night orders":
                    impact.orders.map(
                        "{:,.0f}".format
                    ),

                "Current / order":
                    impact.per_order.map(
                        "₹{:.2f}".format
                    ),

                "Simulated / order":
                    impact.after.map(
                        "₹{:.2f}".format
                    ),

                "Total contribution":
                    impact.total_after.map(
                        "₹{:,.2f}".format
                    ),

                "Minimum fee":
                    impact.minimum.map(
                        "₹{}".format
                    )

            }).set_index("City")

        )

        st.subheader("Recommended next step")

        below = impact[
            impact.after < 0
        ]

        if not below.empty:

            names = ", ".join(below.city)

            st.warning(
                f"{names} would still have "
                f"negative night contribution."
            )

            st.write(
                "Review night store costs, rider "
                "costs and order volume before "
                "raising fees further."
            )

        else:

            st.success(
                "All selected cities cover night "
                "costs under this scenario."
            )

            st.write(
                "Test the proposed fee with a "
                "small customer group before expansion."
            )

        st.caption(
            "Actual customer demand may change "
            "when delivery fees increase."
        )


# ==========================================
# TAB 4 - DEMAND FORECASTING
# ==========================================

with forecast:

    st.subheader(
        "Night Order Demand Forecasting"
    )

    if not valid:

        st.info(
            "Select a complete date range."
        )

    else:

        st.caption(
            f"{city} · Each forecast uses "
            f"the previous seven nights."
        )

        forecast_data = pd.DataFrame({

            "Actual Orders":
                daily_orders,

            "7-Day Moving Average":
                moving_average

        })

        if daily_orders.isna().any():

            st.warning(
                "Night data is missing for some dates."
            )

        elif len(daily_orders) < 7:

            st.warning(
                "Select at least 7 days "
                "to forecast the next night."
            )

        else:

            left, right = st.columns(2)

            left.metric(
                "Next Day Predicted Orders",
                f"{estimate:,.0f}"
            )

            left.caption(
                f"Estimated night orders for "
                f"{next_date:%d %b %Y}"
            )

            if mae is not None:

                right.metric(
                    "Mean Absolute Error (MAE)",
                    f"{mae:.2f}"
                )

                right.caption(
                    f"Average error across "
                    f"{len(errors)} historical "
                    f"forecast dates."
                )

            else:

                right.info(
                    "Select at least 8 days "
                    "to measure forecast error."
                )

        st.subheader(
            "Night orders and recent trend"
        )

        st.line_chart(forecast_data)

        st.caption(
            "The moving average includes the date "
            "shown. Historical predictions use "
            "only earlier observations."
        )

        if mae is not None:

            with st.expander(
                "Check the historical forecasts"
            ):

                history = pd.DataFrame({

                    "Actual orders":
                        daily_orders,

                    "Forecast":
                        predicted,

                    "Absolute error":
                        errors

                }).dropna()

                st.dataframe(
                    history.round(2),
                    width="stretch"
                )

                st.download_button(
                    "Download forecast history",
                    history.round(2).to_csv(),
                    "forecast_history.csv",
                    mime="text/csv"
                )


# ==========================================
# TAB 5 - HOURLY PROFITABILITY
# ==========================================

with hourly:

    st.subheader(
        "Hourly Profitability Analysis"
    )

    st.caption(
        "All cities and full launch period. "
        "Filters do not apply."
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Peak Order Hour",
        f"{int(peak.hour):02d}:00"
    )

    col2.metric(
        "Highest Contribution Hour",
        f"{int(profit.hour):02d}:00"
    )

    col3.metric(
        "Highest Loss Hour",
        f"{int(loss.hour):02d}:00"
    )

    st.subheader(
        "Hourly Contribution Analysis"
    )

    chart = alt.Chart(
        hourly_data
    ).mark_bar().encode(

        x=alt.X(
            "hour:O",
            title="Hour of Day (IST)"
        ),

        y=alt.Y(
            "total_margin:Q",
            title="Contribution (₹)"
        ),

        color=alt.condition(
            "datum.total_margin < 0",
            alt.value("#EF4444"),
            alt.value("#10B981")
        ),

        tooltip=[
            "hour",
            "total_orders",
            "total_margin",
            "margin_per_order"
        ]

    ).properties(height=350)

    st.altair_chart(
        chart,
        width="stretch"
    )

    st.subheader("Hourly Order Volume")

    order_chart = alt.Chart(
        hourly_data
    ).mark_bar(

        color="#6366F1"

    ).encode(

        x=alt.X(
            "hour:O",
            title="Hour of Day (IST)"
        ),

        y=alt.Y(
            "total_orders:Q",
            title="Total Orders"
        ),

        tooltip=[
            "hour",
            "total_orders"
        ]

    ).properties(height=300)

    st.altair_chart(
        order_chart,
        width="stretch"
    )

    st.subheader("Day vs Night Operating Costs")

    col1, col2 = st.columns(2)

    col1.metric(
        "Average day cost / order",
        f"₹{day_cost:.2f}"
    )

    col2.metric(
        "Average night cost / order",
        f"₹{night_cost:.2f}"
    )

    st.subheader("Key Business Insights")

    st.success(
        f"{int(peak.hour):02d}:00 records "
        f"the highest order volume with "
        f"{int(peak.total_orders):,} orders."
    )

    st.success(
        f"{int(profit.hour):02d}:00 records "
        f"the highest total contribution "
        f"of ₹{profit.total_margin:,.2f}."
    )

    st.warning(
        f"{int(loss.hour):02d}:00 records "
        f"the highest total loss of "
        f"₹{abs(loss.total_margin):,.2f}."
    )

    st.info(
        "Review night operating costs and "
        "test city-specific delivery fees."
    )

    missing_hours = sorted(
        set(range(24)) -
        set(hourly_data["hour"].astype(int))
    )

    if missing_hours:

        missing_text = ", ".join(
            f"{hour:02d}:00"
            for hour in missing_hours
        )

        st.caption(
            f"No records are available for "
            f"these hours: {missing_text}."
        )

    st.subheader("Hourly Performance Data")

    st.dataframe(
        hourly_data,
        width="stretch",
        hide_index=True
    )

    st.download_button(
        "Download hourly profitability data",
        hourly_data.to_csv(index=False),
        "hourly_profitability.csv",
        mime="text/csv"
    )


# ==========================================
# CHATBOT CALCULATION FUNCTIONS
# ==========================================

def extract_fee(question):

    text = question.lower()

    patterns = [
        r"(?:₹|rs\.?|inr)\s*(\d+(?:\.\d+)?)",
        r"(\d+(?:\.\d+)?)\s*(?:rupees|rupee|rs|inr)",
        r"(\d+(?:\.\d+)?)\s*(?:extra|delivery fee)",
        r"(?:fee|charge)\s*(?:of|by|is|=)?\s*(\d+(?:\.\d+)?)"
    ]

    amounts = set()

    for pattern in patterns:

        matches = re.findall(pattern, text)

        for value in matches:

            amounts.add(float(value))

    if len(amounts) == 1:

        return amounts.pop()

    return None


def direct_fee_answer(question):

    if not valid:

        return None

    text = question.lower()

    fee_words = [
        "fee",
        "charge",
        "extra",
        "surcharge",
        "delivery cost",
        "கட்டணம்"
    ]

    if not any(word in text for word in fee_words):

        return None

    # Avoid applying current data to a different period.

    if re.search(
        r"\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)"
        r"[a-z]*\b|\b20\d{2}\b",
        text
    ):

        return None

    if any(
        word in text
        for word in [
            "reduce",
            "decrease",
            "discount",
            "percentage",
            "%",
            "compare",
            "daytime",
            "free delivery",
            "rider",
            "packaging"
        ]
    ):

        return None

    amount = extract_fee(question)

    if amount is None:

        return None

    if amount > 10000:

        return None

    mentioned = [
        name for name in data.city.unique()
        if name.lower() in text
    ]

    if len(mentioned) > 1:

        return None

    if mentioned:

        market = mentioned[0]

    elif (
        "all cities" in text
        or "overall" in text
    ):

        market = "All cities"

    else:

        market = st.session_state.get(
            "last_market", city
        )

    if market == "All cities":

        if city != "All cities":

            return (
                "Please select All cities in the "
                "Market filter for an overall calculation."
            )

        orders = n.orders
        margin = n.margin

    else:

        matching = cities[
            cities.city == market
        ]

        if matching.empty:

            return (
                f"Please select {market} or All cities "
                f"in the Market filter."
            )

        row = matching.iloc[0]

        orders = row.orders
        margin = row.margin

    st.session_state.last_market = market

    result = calculate_simulation(
        orders,
        margin,
        amount
    )

    current = result["current_margin"]
    total = result["current_total"]
    additional = result["additional_revenue"]
    new_total = result["new_total"]
    after = result["new_margin"]
    minimum = result["minimum_fee"]

    tanglish = any(
        word in text
        for word in [
            "tanglish",
            "evlo",
            "enna",
            "panna",
            "varuma",
            "varuthu",
            "sollu",
            "iruku",
            "irukku",
            "namma"
        ]
    )

    tamil = bool(
        re.search(r"[\u0B80-\u0BFF]", question)
    )

    if tamil:

        if round(new_total, 2) < 0:

            conclusion = (
                f"₹{amount:g} கூடுதல் கட்டணம் "
                f"வசூலித்தாலும் ஒரு ஆர்டருக்கு "
                f"₹{abs(after):.2f} இழப்பு இருக்கும்."
            )

        elif round(new_total, 2) > 0:

            conclusion = (
                f"₹{amount:g} கூடுதல் கட்டணம் "
                f"வசூலித்தால் ஒரு ஆர்டருக்கு "
                f"₹{after:.2f} நேர்மறை பங்களிப்பு கிடைக்கும்."
            )

        else:

            conclusion = "வரவும் செலவும் சமமாக இருக்கும்."

        assumption = (
            "ஆர்டர்களின் எண்ணிக்கையும் செலவுகளும் "
            "மாறாமல் இருக்கும் எனக் கணக்கிடப்பட்டுள்ளது."
        )

    elif tanglish:

        if round(new_total, 2) < 0:

            conclusion = (
                f"{market} la ₹{amount:g} extra fee "
                f"charge pannalum oru order-ku "
                f"₹{abs(after):.2f} loss irukkum. "
                f"Total remaining loss "
                f"₹{abs(new_total):,.2f}."
            )

        elif round(new_total, 2) > 0:

            conclusion = (
                f"{market} la ₹{amount:g} extra fee "
                f"charge panna oru order-ku "
                f"₹{after:.2f} positive contribution "
                f"kidaikkum. Total contribution "
                f"₹{new_total:,.2f}."
            )

        else:

            conclusion = (
                "Indha fee-la break-even achieve aagum."
            )

        assumption = (
            "Order count-um delivery costs-um "
            "change aagadhu nu assume pannirukkom."
        )

    else:

        if round(new_total, 2) < 0:

            conclusion = (
                f"An extra ₹{amount:g} fee would "
                f"still leave a loss of "
                f"₹{abs(after):.2f} per night order."
            )

        elif round(new_total, 2) > 0:

            conclusion = (
                f"An extra ₹{amount:g} fee would "
                f"produce a positive contribution "
                f"of ₹{after:.2f} per night order."
            )

        else:

            conclusion = (
                "The selected fee achieves break-even."
            )

        assumption = (
            "Assumes unchanged order volume, "
            "discounts and operating costs."
        )

    return f"""
### {market} — Night delivery simulation

**{conclusion}**

| Metric | Value |
|---|---:|
| Night orders | {int(orders):,} |
| Current margin per order | ₹{current:.2f} |
| Current total contribution | ₹{total:,.2f} |
| Extra fee per order | ₹{amount:g} |
| Additional fee collection | ₹{additional:,.2f} |
| New margin per order | ₹{after:.2f} |
| New total contribution | ₹{new_total:,.2f} |
| Minimum whole-rupee fee | ₹{minimum} |

**Calculation**

₹{total:,.2f} + ({int(orders):,} × ₹{amount:g})
= ₹{new_total:,.2f}

{assumption}

Calculated directly from the selected dashboard data.
"""


# ==========================================
# TAB 6 - ASK NIGHT OWL
# ==========================================

with chatbot:

    st.subheader("🤖 Ask Night Owl")

    st.write(
        "Your AI-powered business analytics assistant"
    )

    st.caption(
        "Ask questions about delivery performance, "
        "profitability, demand forecasting, "
        "experiments or general topics."
    )

    if valid:

        st.info(
            f"Selected market: {city} | "
            f"{dates[0]:%d %b %Y} to "
            f"{dates[1]:%d %b %Y}"
        )

        # Forecast Summary

        if estimate is not None:

            forecast_summary = (
                f"Forecast date: {next_date}. "
                f"Predicted night orders: "
                f"{estimate:.0f}."
            )

        else:

            forecast_summary = (
                "Forecast unavailable. "
                "Seven complete days are required."
            )

        if mae is not None:

            forecast_summary += (
                f" Historical MAE: {mae:.2f}. "
                f"Evaluated on {len(errors)} dates."
            )

        # Selected Market Summary

        business_data = f"""

        BUSINESS NAME: Zippto Night Owl

        SELECTED MARKET: {city}

        START DATE: {dates[0]}

        END DATE: {dates[1]}

        Total orders: {g.orders.sum():,.0f}

        Night orders: {n.orders:,.0f}

        Day orders: {d.orders:,.0f}

        Night order share:
        {n.orders/g.orders.sum():.2%}

        Night margin per order:
        ₹{n.per_order:.2f}

        Day margin per order:
        ₹{d.per_order:.2f}

        Night average order value:
        ₹{n.gmv/n.orders:.2f}

        Day average order value:
        ₹{d.gmv/d.orders:.2f}

        Night gross GMV:
        ₹{n.gmv:,.2f}

        Day gross GMV:
        ₹{d.gmv:,.2f}

        Night net GMV:
        ₹{n.net:,.2f}

        Day net GMV:
        ₹{d.net:,.2f}

        Night on-time delivery:
        {n.ontime/n.orders:.2%}

        Day on-time delivery:
        {d.ontime/d.orders:.2%}

        Night refunds as percentage of GMV:
        {(n.gmv-n.net)/n.gmv:.2%}

        Day refunds as percentage of GMV:
        {(d.gmv-d.net)/d.gmv:.2%}

        Total night contribution:
        ₹{n.margin:,.2f}

        Total day contribution:
        ₹{d.margin:,.2f}

        Lowest selected night margin per order:
        {worst.city} at ₹{worst.per_order:.2f}

        Approximate break-even fee:
        ₹{break_even:.4f}

        Minimum whole-rupee fee:
        ₹{min_fee}

        Current simulator fee:
        ₹{fee}

        Simulated margin:
        ₹{new_margin:.2f}

        Simulated total contribution:
        ₹{simulated_total:,.2f}

        Demand forecasting method:
        Seven-day moving average.

        {forecast_summary}

        """

        # Verified City Calculations

        city_details = ""

        for _, row in cities.iterrows():

            city_orders = int(row["orders"])

            city_total = row["margin"]

            city_margin = row["per_order"]

            city_details += f"""

            CITY: {row['city']}

            Night orders: {city_orders}

            Night margin per order:
            ₹{city_margin:.2f}

            Total night contribution:
            ₹{city_total:,.2f}

            Night average order value:
            ₹{row['gmv']/city_orders:.2f}

            Night net GMV:
            ₹{row['net']:,.2f}

            Night on-time delivery:
            {row['ontime']/city_orders:.2%}

            Night refunds / GMV:
            {(row['gmv']-row['net'])/row['gmv']:.2%}

            Approximate break-even fee:
            ₹{max(0,-city_margin):.4f}

            Minimum whole-rupee fee:
            ₹{ceil(max(0,-city_margin))}

            Fee, margin per order, total contribution:

            """

            for amount in sorted(
                {0, 10, 20, 22, 25, 30, 50, 53, fee}
            ):

                calculation = calculate_simulation(
                    city_orders,
                    city_total,
                    amount
                )

                city_details += (
                    f"₹{amount}, "
                    f"₹{calculation['new_margin']:.2f}, "
                    f"₹{calculation['new_total']:.2f}\n"
                )

        business_data += city_details

    else:

        business_data = """
        Selected delivery data is unavailable.
        Ask the user to select a complete
        date range for delivery metrics.
        """


    # Full Launch Period Data

    business_data += f"""

    FULL LAUNCH PERIOD

    Reporting dates: {lo} to {hi}

    All cities and all dates.

    The following metrics do not change
    with selected market and date filters.

    FREE DELIVERY EXPERIMENT

    Control assigned users:
    {int(c['size']):,}

    Free delivery assigned users:
    {int(f['size']):,}

    Control night orders:
    {int(c['sum']):,}

    Free delivery night orders:
    {int(f['sum']):,}

    Control orders per user:
    {c['mean']:.4f}

    Free delivery orders per user:
    {f['mean']:.4f}

    Relative lift in orders per assigned user:
    {lift:.3%}

    Extra night orders per 100 users:
    {diff*100:.2f}

    Approximate 95% confidence interval
    for extra orders per 100 assigned users:
    {(diff-error)*100:.2f} to {(diff+error)*100:.2f}

    Control buyer share:
    {c['buyers']/c['size']:.2%}

    Free delivery buyer share:
    {f['buyers']/f['size']:.2%}

    HOURLY ANALYSIS

    Peak order hour:
    {int(peak.hour):02d}:00 IST

    Peak order volume:
    {int(peak.total_orders):,}

    Highest contribution hour:
    {int(profit.hour):02d}:00 IST

    Highest total contribution:
    ₹{profit.total_margin:,.2f}

    Highest total loss hour:
    {int(loss.hour):02d}:00 IST

    Lowest total contribution:
    ₹{loss.total_margin:,.2f}

    Lowest margin per order hour:
    {int(worst_unit.hour):02d}:00 IST

    Lowest hourly margin per order:
    ₹{worst_unit.margin_per_order:.2f}

    VERIFIED FULL-PERIOD UNIT ECONOMICS

    Average night operating cost per order:
    ₹{night_cost:.2f}

    Average day operating cost per order:
    ₹{day_cost:.2f}

    Average night contribution revenue per order:
    ₹{night_revenue:.2f}

    Average day contribution revenue per order:
    ₹{day_revenue:.2f}

    Hourly report:

    {hourly_data.round(2).to_csv(index=False)}

    """


    # ======================================
    # AI SYSTEM PROMPT
    # ======================================

    system_prompt = f"""

    You are Ask Night Owl, an intelligent
    business analytics assistant for Zippto.

    Help users understand business performance,
    operational efficiency, profitability,
    experiments and demand forecasting.

    Follow these rules carefully.

    DATA ACCURACY

    1. Use supplied dashboard data for all
       Zippto-specific numerical answers.

    2. Never invent numbers or company facts.

    3. If requested information is unavailable,
       say it is unavailable.

    4. Never confuse overall market figures
       with individual city figures.

    5. Use the verified city data when a user
       asks about a specific city.

    6. If a requested city is unavailable,
       ask the user to change the market filter.

    7. Never invent order counts.

    8. Never produce incomplete calculations
       or question marks in numerical answers.
       If a calculation cannot be verified,
       explain the limitation.

    9. Use verified fee simulations whenever
       the requested fee is available.

    10. A negative average margin does not
        mean every individual order loses money.

    BUSINESS DEFINITIONS

    11. Night means midnight to before 4 AM IST.

    12. Contribution equals 22 percent of
        (GMV minus discount) plus delivery fees,
        less rider, packaging and applicable
        night store costs.

    13. Refunds reduce net GMV.
        They are excluded from the dashboard
        contribution calculation.
        Do not count them as contribution losses.

    14. Average order value is different from
        company revenue per order.

    15. Night operating costs are higher than
        day operating costs in the supplied
        full-period hourly data.

    16. Never assume night and day costs
        are identical.

    17. Distinguish highest total loss
        from highest loss per order.

    18. Explain that fee simulations assume
        unchanged demand, discounts and costs.

    19. The minimum whole-rupee fee can produce
        positive contribution because it is
        rounded upward.

    20. Never claim the rounded whole-rupee
        fee produces exactly zero margin
        unless verified by the calculation.

    EXPERIMENT AND FORECASTING

    21. Relative lift refers to orders per
        assigned user, not buyer conversion.

    22. Increased order frequency does not
        automatically establish profitability.

    23. Forecasts are estimates based on
        historical demand.

    24. Do not invent forecasts for dates
        beyond the supplied prediction.

    25. Historical validation uses only
        previous observations.

    RESPONSE STYLE

    26. Answer in the user's language.

    27. If the user asks in Tanglish,
        respond in natural Tanglish using
        Tamil words written in English letters.

    28. If the user asks in Tamil,
        respond in Tamil.

    29. Use simple, professional English
        for English questions.

    30. Use Indian Rupees for monetary values.

    31. Clearly distinguish verified facts
        from possible explanations.

    32. Provide actionable business suggestions
        without inventing supporting evidence.

    33. General knowledge questions may be
        answered using general knowledge.

    34. Never reveal credentials or confidential
        application configuration.

    35. Keep responses concise and readable.

    36. Prioritise current verified data over
        previous chatbot messages.

    37. Do not claim to have live company data.

    38. Do not change numerical facts because
        a user requests a different result.

    VERIFIED DASHBOARD DATA

    {business_data}

    """


    # ======================================
    # CHAT HISTORY
    # ======================================

    if "messages" not in st.session_state:

        st.session_state.messages = []

    current_context = (
        city,
        tuple(dates),
        fee
    )

    if (
        st.session_state.get("chat_context")
        != current_context
    ):

        st.session_state.messages = []

        st.session_state.chat_context = (
            current_context
        )

        st.session_state.last_market = city


    # ======================================
    # SUGGESTED QUESTIONS
    # ======================================

    st.markdown("#### Suggested questions")

    selected_question = None

    q1, q2, q3 = st.columns(3)

    with q1:

        if st.button(
            "Why are night orders losing money?",
            key="question1",
            width="stretch"
        ):

            selected_question = (
                "Why are night orders losing money? "
                "Explain using verified cost and "
                "revenue data."
            )

    with q2:

        if st.button(
            "Which city has the highest loss per order?",
            key="question2",
            width="stretch"
        ):

            selected_question = (
                "Which selected city has the highest "
                "night loss per order?"
            )

    with q3:

        if st.button(
            "What if delivery fee increases by ₹25?",
            key="question3",
            width="stretch"
        ):

            selected_question = (
                f"What happens if {city} charges "
                f"an extra ₹25 per night order?"
            )

    q4, q5, q6 = st.columns(3)

    with q4:

        if st.button(
            "Predict next day's orders",
            key="question4",
            width="stretch"
        ):

            selected_question = (
                "What is the next day's night "
                "order forecast and historical MAE?"
            )

    with q5:

        if st.button(
            "Explain the A/B test",
            key="question5",
            width="stretch"
        ):

            selected_question = (
                "Explain the free delivery "
                "experiment results."
            )

    with q6:

        if st.button(
            "Suggest a recovery strategy",
            key="question6",
            width="stretch"
        ):

            selected_question = (
                "Suggest a practical profit recovery "
                "strategy using the available data."
            )

    st.divider()


    # ======================================
    # CLEAR CHAT
    # ======================================

    if st.button("🗑️ Clear Chat"):

        st.session_state.messages = []

        st.session_state.last_market = city


    # ======================================
    # DISPLAY PREVIOUS MESSAGES
    # ======================================

    for message in st.session_state.messages:

        with st.chat_message(message["role"]):

            st.markdown(message["content"])


    st.caption(
        "AI questions, recent conversation and "
        "aggregated dashboard metrics may be sent "
        "to Groq for processing. Do not enter "
        "passwords or personal information."
    )


    # ======================================
    # USER INPUT
    # ======================================

    question = st.chat_input(
        "Ask Night Owl anything...",
        max_chars=1000
    )

    if selected_question:

        question = selected_question


    # ======================================
    # GENERATE RESPONSE
    # ======================================

    if question and question.strip():

        question = question.strip()

        with st.chat_message("user"):

            st.markdown(question)

        answer = None

        # Remember an explicitly mentioned city.

        mentioned_cities = [
            name for name in data.city.unique()
            if name.lower() in question.lower()
        ]

        if len(mentioned_cities) == 1:

            st.session_state.last_market = (
                mentioned_cities[0]
            )

        elif "all cities" in question.lower():

            st.session_state.last_market = city

        try:

            # Python handles supported fee calculations.

            answer = direct_fee_answer(question)

            # Groq handles other questions.

            if answer is None:

                client = Groq(
                    api_key=st.secrets["GROQ_API_KEY"],
                    timeout=30.0,
                    max_retries=1
                )

                messages = [
                    {
                        "role": "system",
                        "content": system_prompt
                    }
                ]

                messages.extend(
                    st.session_state.messages[-6:]
                )

                messages.append({
                    "role": "user",
                    "content": question
                })

                with st.spinner(
                    "Analysing your question..."
                ):

                    response = (
                        client.chat.completions.create(
                            model="openai/gpt-oss-20b",
                            messages=messages,
                            temperature=0.1,
                            max_completion_tokens=1500
                        )
                    )

                    answer = (
                        response.choices[0]
                        .message.content
                    )

            if answer:

                with st.chat_message("assistant"):

                    st.markdown(answer)

                st.session_state.messages.append({
                    "role": "user",
                    "content": question
                })

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer
                })

                st.session_state.messages = (
                    st.session_state.messages[-20:]
                )

            else:

                st.warning(
                    "No response received. "
                    "Please try again."
                )

        except Exception as e:

            error_name = type(e).__name__

            if error_name == "RateLimitError":

                st.warning(
                    "AI usage limit reached. "
                    "Please wait and try again."
                )

            elif error_name == "AuthenticationError":

                st.error(
                    "API authentication failed. "
                    "Check your Groq API key."
                )

            elif error_name == "NotFoundError":

                st.error(
                    "The selected AI model "
                    "is unavailable."
                )

            elif error_name == "APIConnectionError":

                st.error(
                    "Unable to connect to Groq. "
                    "Check your internet connection."
                )

            elif error_name == "APITimeoutError":

                st.warning(
                    "The AI request timed out. "
                    "Please try again."
                )

            elif error_name in [
                "KeyError",
                "StreamlitSecretNotFoundError"
            ]:

                st.error(
                    "Groq API key is missing. "
                    "Check Streamlit secrets."
                )

            else:

                st.error(
                    f"AI request failed: {error_name}"
                )

    st.divider()

    st.caption(
        "Powered by Groq • GPT OSS 20B • "
        "Python • Pandas"
    )

    st.caption(
        "Supported fee calculations use Python. "
        "AI-generated explanations may contain "
        "errors. Verify important business decisions "
        "against the dashboard."
    )
