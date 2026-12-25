"""Zippto Night Owl Dashboard"""

from math import ceil
from pathlib import Path
import pandas as pd
import streamlit as st
import altair as alt

# Page Configuration

st.set_page_config(
    page_title="Zippto | Night Owl",
    page_icon="🌙",
    layout="wide"
)

# Load Data

base = Path(__file__).parent

data = pd.read_csv(
    base / "daily.csv",
    parse_dates=["date"]
)

ab = pd.read_csv(
    base / "experiment.csv",
    index_col=0
)

# Dashboard Styling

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
    </style>
    """,
    unsafe_allow_html=True
)

# Dashboard Header

st.caption(
    "ZIPPTO / OPERATIONS • 28 SEP – 22 NOV 2026 • IST"
)

st.title("Night Owl")

# Global Filters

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
    "Filters apply to delivery economics, the simulator and forecasting. "
    "The experiment and hourly report use all cities and dates."
)

# Dashboard Tabs

ops, test, sim, forecast, hourly = st.tabs(
    [
        "Delivery economics",
        "Free delivery experiment",
        "Profit Recovery Simulator",
        "Demand Forecasting",
        "Hourly Profitability"
    ]
)


# ==========================================
# TAB 1 - DELIVERY ECONOMICS
# ==========================================

with ops:

    if len(dates) != 2:

        st.info("Choose an end date to complete the range.")

    else:

        df = data[
            data.date.dt.date.between(*dates)
        ]

        if city != "All cities":
            df = df[df.city == city]

        def totals(frame, key):

            g = frame.groupby(key)[
                ["orders", "gmv", "net", "ontime", "margin"]
            ].sum()

            g["per_order"] = g.margin / g.orders

            return g.reset_index()

        g = totals(df, "period").set_index("period")

        n = g.loc["Night"]
        d = g.loc["Day"]

        cols = st.columns(4)

        for col, label, value in zip(
            cols,
            [
                "Night orders",
                "Night share",
                "Night margin / order",
                "Day margin / order"
            ],
            [
                f"{n.orders:,.0f}",
                f"{n.orders / g.orders.sum():.2%}",
                f"₹{n.per_order:.2f}",
                f"₹{d.per_order:.2f}"
            ]
        ):
            col.metric(label, value)

        night = df[df.period == "Night"]

        cities = totals(
            night, "city"
        ).sort_values("per_order")

        worst = cities.iloc[0]

        st.write(
            f"**{worst.city}** "
            f"{'has the lowest night margin' if city == 'All cities' else 'night margin'} "
            f"at **₹{worst.per_order:.2f} per order**. "
            f"Night orders average ₹{n.gmv/n.orders:.2f} "
            f"versus ₹{d.gmv/d.orders:.2f} by day."
        )

        a, b = st.columns([3, 2])

        with a:

            st.subheader("Daily contribution per order")

            trend = totals(df, ["date", "period"])

            line = alt.Chart(trend).mark_line(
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

            bar = alt.Chart(cities).mark_bar(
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
                    alt.value("#d65242"),
                    alt.value("#058577")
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
                (g.gmv / g.orders).map("₹{:.2f}".format),

            "On time":
                (g.ontime / g.orders).map("{:.2%}".format),

            "Refunds / GMV":
                ((g.gmv - g.net) / g.gmv).map("{:.2%}".format),

            "Total contribution":
                g.margin.map("₹{:,.2f}".format)

        })

        st.table(comparison)

        st.caption(
            "Night covers midnight to before 4 AM IST. "
            "Contribution uses 22% of (GMV − discount) "
            "plus delivery fees, less rider, packaging "
            "and enabled night store costs. "
            "Refunds reduce net GMV and are reported "
            "separately from contribution."
        )

        st.download_button(
            "Download selected daily data",
            df.to_csv(index=False),
            "zippto_selection.csv"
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
        "Includes users with zero orders. "
        "Delivery filters do not apply here."
    )

    f = ab.loc["free_delivery"]
    c = ab.loc["control"]

    diff = f["mean"] - c["mean"]

    error = 1.96 * (
        f["var"] / f["size"] +
        c["var"] / c["size"]
    ) ** 0.5

    for col, label, val in zip(

        st.columns(3),

        [
            "Control orders / user",
            "Free delivery orders / user",
            "Relative lift"
        ],

        [
            f"{c['mean']:.4f}",
            f"{f['mean']:.4f}",
            f"{diff/c['mean']:+.3%}"
        ]

    ):
        col.metric(label, val)

    st.write(
        f"Free delivery users placed "
        f"**{diff*100:.2f} extra night orders "
        f"per 100 assigned users**. "
        f"The approximate 95% confidence interval is "
        f"{(diff-error)*100:.2f} to "
        f"{(diff+error)*100:.2f} "
        f"extra orders per 100 users."
    )

    show = ab[["size", "sum", "buyers"]].copy()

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

    st.info(
        "The offer increased observed order frequency. "
        "Before expanding, compare contribution per "
        "assigned user across groups, including "
        "the delivery fees waived."
    )

    st.caption(
        "The interval uses independent user counts "
        "and a large-sample normal approximation "
        "for the absolute difference in group means. "
        "Relative lift divides that difference "
        "by the control mean."
    )


# ==========================================
# TAB 5 - HOURLY PROFITABILITY
# ==========================================

with hourly:

    st.subheader("Hourly Profitability Analysis")

    hourly_data = pd.read_csv(
        base.parent / "reports" / "hourly_profitability.csv"
    )

    st.caption(
        "All cities and full launch period. "
        "Filters do not apply."
    )

    # Calculate Key Metrics

    peak = hourly_data.loc[
        hourly_data["total_orders"].idxmax()
    ]

    profit = hourly_data.loc[
        hourly_data["total_margin"].idxmax()
    ]

    loss = hourly_data.loc[
        hourly_data["total_margin"].idxmin()
    ]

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

    # Hourly Contribution Chart

    st.subheader("Hourly Contribution Analysis")

    chart = alt.Chart(hourly_data).mark_bar().encode(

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

    # Hourly Order Volume Chart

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

    # Business Insights

    st.subheader("Key Business Insights")

    st.success(
        f"{int(peak.hour):02d}:00 records the highest "
        f"order volume with {int(peak.total_orders):,} orders."
    )

    st.success(
        f"{int(profit.hour):02d}:00 records the highest "
        f"total contribution of ₹{profit.total_margin:,.2f}."
    )

    st.warning(
        f"{int(loss.hour):02d}:00 records the highest "
        f"total loss of ₹{abs(loss.total_margin):,.2f}."
    )

    st.info(
        "Review night operating costs and "
        "test city-specific delivery fees."
    )

    st.caption(
        "No records are available between 4 AM "
        "and before 6 AM in the hourly report."
    )

    # Hourly Data Table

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
# TAB 3 - PROFIT RECOVERY SIMULATOR
# ==========================================

with sim:

    st.subheader("Profit Recovery Simulator")

    if len(dates) != 2:

        st.info(
            "Choose both dates above to run the simulator."
        )

        with forecast:
            st.info(
                "Choose both dates above to estimate night orders."
            )

        st.stop()

    st.write(
        f"**{city}** · "
        f"{dates[0]:%d %b} to {dates[1]:%d %b %Y} · "
        f"{n.orders:,.0f} night orders"
    )

    st.caption(
        "Assumes every night order pays the extra fee. "
        "Order volume, discounts and costs stay unchanged."
    )

    fee = st.slider(
        "Extra delivery fee (₹ per night order)",
        0,
        100,
        0
    )

    # Margin Calculations

    current_margin = n.per_order

    new_margin = current_margin + fee

    break_even = max(0, -current_margin)

    min_fee = ceil(break_even)

    simulated_total = n.margin + n.orders * fee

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

    if round(simulated_total, 2) == 0:

        st.info(
            "Break-even reached. "
            "Total night contribution is zero "
            "to the nearest paisa."
        )

    elif simulated_total > 0:

        st.success(
            f"Positive contribution · "
            f"₹{simulated_total:,.2f} "
            f"across the selected night orders."
        )

    else:

        st.warning(
            f"Negative contribution · "
            f"₹{abs(simulated_total):,.2f} "
            f"still to recover across "
            f"the selected night orders."
        )

    left, right = st.columns([3, 2])

    with left:

        st.subheader("Current vs simulated margin")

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
                alt.value("#dc624e"),
                alt.value("#0da389")
            ),

            tooltip=[
                "Scenario:N",
                alt.Tooltip(
                    "Margin:Q",
                    title="₹ / order",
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
            "Break-even extra fee",
            f"₹{break_even:.2f}"
        )

        if min_fee:

            st.caption(
                f"The slider uses whole rupees. "
                f"The smallest extra fee that covers "
                f"the current loss is ₹{min_fee} "
                f"per night order."
            )

        else:

            st.caption(
                "The selected night orders "
                "already cover their costs."
            )

        if min_fee > 100:

            st.write(
                "The required fee exceeds "
                "the slider range."
            )

    # City-level Simulation

    st.subheader("Which cities cover their costs?")

    impact = cities[
        ["city", "orders", "per_order"]
    ].copy()

    impact["after"] = impact.per_order + fee

    impact["minimum"] = impact.per_order.apply(
        lambda value: ceil(max(0, -value))
    )

    st.table(

        pd.DataFrame({

            "City":
                impact.city,

            "Night orders":
                impact.orders.map("{:,.0f}".format),

            "Current / order":
                impact.per_order.map("₹{:.2f}".format),

            "Simulated / order":
                impact.after.map("₹{:.2f}".format),

            "Minimum whole-rupee fee":
                impact.minimum.map("₹{}".format)

        }).set_index("City")

    )

    # Business Recommendations

    st.subheader("Recommended next step")

    below = impact[impact.after < 0]

    if not below.empty:

        names = ", ".join(below.city)

        st.write(
            f"**{names}** would still have negative "
            f"night contribution. Review store costs "
            f"and order volume by hour before "
            f"raising fees further."
        )

    else:

        if fee:

            st.write(
                "All selected cities cover night costs "
                "in this scenario. Test the fee on a "
                "small group and track order volume "
                "and contribution per assigned user "
                "before expanding."
            )

        else:

            st.write(
                "The selected cities already cover "
                "night costs. Monitor demand before "
                "considering a fee increase."
            )

    st.caption(
        "This scenario estimates contribution "
        "under fixed demand. The free delivery "
        "experiment does not predict demand "
        "at a higher fee."
    )


# ==========================================
# TAB 4 - DEMAND FORECASTING
# ==========================================

with forecast:

    st.subheader("Night Order Demand Forecasting")

    st.caption(
        f"{city} · Each forecast uses the previous "
        f"seven nights in the selected range."
    )

    # Filter Night Orders

    night_data = df[
        df["period"] == "Night"
    ]

    daily_orders = (
        night_data.groupby("date")["orders"]
        .sum()
        .sort_index()
    )

    calendar = pd.date_range(
        dates[0],
        dates[1],
        name="date"
    )

    daily_orders = daily_orders.reindex(calendar)

    if daily_orders.isna().any():

        st.warning(
            "Night data is missing for some dates. "
            "Choose a complete range."
        )

        st.stop()

    # 7-Day Moving Average

    moving_average = daily_orders.rolling(7).mean()

    forecast_data = pd.DataFrame({

        "Actual Orders": daily_orders,

        "7-Day Moving Average": moving_average

    })

    if len(daily_orders) < 7:

        st.warning(
            "Select at least 7 days to "
            "forecast the next night."
        )

    else:

        next_date = (
            daily_orders.index[-1] +
            pd.Timedelta(days=1)
        )

        estimate = moving_average.iloc[-1]

        left, right = st.columns(2)

        left.metric(
            "Next Day Predicted Orders",
            f"{estimate:,.0f}"
        )

        left.caption(
            f"Estimated night orders for "
            f"{next_date:%d %b %Y}"
        )

        # Historical Forecast Validation

        predicted = moving_average.shift(1)

        errors = (
            daily_orders - predicted
        ).abs().dropna()

        if len(errors) > 0:

            mae = errors.mean()

            right.metric(
                "Mean Absolute Error (MAE)",
                f"{mae:.2f}"
            )

            right.caption(
                f"Average error in orders across "
                f"{len(errors)} historical forecast dates."
            )

        else:

            right.info(
                "Select at least 8 days "
                "to measure forecast error."
            )

    # Forecast Chart

    st.subheader("Night orders and recent trend")

    st.line_chart(forecast_data)

    st.caption(
        "The trend includes the date shown. "
        "For each historical forecast, the "
        "calculation stops one day earlier."
    )

    # Historical Forecast Table

    if len(daily_orders) >= 8:

        with st.expander(
            "Check the historical forecasts"
        ):

            history = pd.DataFrame({

                "Actual orders": daily_orders,

                "Forecast": predicted,

                "Absolute error": errors

            }).dropna()

            st.dataframe(
                history.round(2),
                width="stretch"
            )
