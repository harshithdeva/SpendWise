import json
import sqlite3

import pandas as pd
import plotly
import plotly.express as px

DB_NAME = "expense.db"
EXPENSE_TYPES = ["Earning", "Spend", "Investment", "Saving"]

# blue, green, orange, purple, red, teal
COLORS = ["#42a5f5", "#66bb6a", "#ffa726", "#ab47bc", "#ef5350", "#26c6da"]
TEXT_COLOR = "#0b2c38"
HOME_AXIS_COLOR = "#222"
GRID_COLOR = "rgba(0,0,0,0.08)"
TRANSPARENT = "rgba(0,0,0,0)"


# --------------- Database -----------------


def connect_db():
    conn = sqlite3.connect(DB_NAME)
    return conn, conn.cursor()


# MySQL version of connect_db. If you switch to it, the queries need %s instead
# of ? and the CREATE TABLE statements in init_db need MySQL syntax.
# import mysql.connector  # pip install mysql-connector-python==8.0.31
# def connect_db(host="localhost", user="root", passwd="123456", port=3306, database='expense',
#                auth_plugin='mysql_native_password'):
#     conn = mysql.connector.connect(host=host, user=user, passwd=passwd, port=port, database=database,
#                                    auth_plugin=auth_plugin)
#     return conn, conn.cursor()


def close_db(connection, cursor):
    cursor.close()
    connection.close()


def init_db():
    """Create the tables if they don't exist. Called once when the app starts."""
    conn, cur = connect_db()
    try:
        cur.execute(
            """CREATE TABLE IF NOT EXISTS user_login (
                user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                username VARCHAR(30) NOT NULL,
                email VARCHAR(30) NOT NULL UNIQUE,
                password VARCHAR(20) NOT NULL
            )"""
        )
        cur.execute(
            """CREATE TABLE IF NOT EXISTS user_expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                pdate DATE NOT NULL,
                expense VARCHAR(10) NOT NULL,
                amount INTEGER NOT NULL,
                pdescription VARCHAR(50),
                FOREIGN KEY (user_id) REFERENCES user_login(user_id)
            )"""
        )
        cur.execute(
            """CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name VARCHAR(50) NOT NULL,
                email VARCHAR(50) NOT NULL,
                phone VARCHAR(20),
                subject VARCHAR(100),
                message TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )"""
        )
        conn.commit()
    finally:
        close_db(conn, cur)


def execute_query(operation, query, params=()):
    """
    Run a query on a fresh connection.
    :param operation: "search" returns the rows, "insert" is for any write
                      (insert, update or delete) and returns None
    :param query: SQL with ? placeholders
    :param params: values for the placeholders
    """
    conn, cur = connect_db()
    try:
        cur.execute(query, params)
        if operation == "search":
            return cur.fetchall()
        conn.commit()
    finally:
        close_db(conn, cur)


# --------------- Data helpers -----------------


def generate_df(df):
    """Clean up Date and Amount, and add the date parts used by the charts."""
    df["Date"] = pd.to_datetime(df["Date"])
    df["Amount"] = pd.to_numeric(df["Amount"], errors="coerce").fillna(0)
    df["Year"] = df["Date"].dt.year
    df["Month_name"] = df["Date"].dt.month_name()
    df["Month"] = df["Date"].dt.month
    df["Day_name"] = df["Date"].dt.day_name()
    df["Day"] = df["Date"].dt.day
    df["Week"] = df["Date"].dt.isocalendar().week
    return df


def num2MB(num):
    """Shorten big numbers: 1500 -> 1.5K, 2000000 -> 2.0M, 3000000000 -> 3.0B"""
    if num < 1000:
        return int(num)
    if num < 1_000_000:
        return f"{round(float(num) / 1_000, 2)}K"
    if num < 1_000_000_000:
        return f"{round(float(num) / 1_000_000, 2)}M"
    return f"{round(float(num) / 1_000_000_000, 2)}B"


def top_tiles(df):
    """Totals for the four tiles, in the same order as EXPENSE_TYPES."""
    totals = df.groupby("Expense")["Amount"].sum()
    return [num2MB(totals.get(expense, 0)) for expense in EXPENSE_TYPES]


def get_monthly_data(df, short=False):
    """
    Totals per expense type for the 3 most recent months that have records.
    :param short: True gives text like 10K, False gives plain numbers
    :return: list of dictionaries, one per month, newest first
    """
    if df.empty:
        return []

    by_month = df.groupby(["Year", "Month"])
    recent_months = sorted(by_month.groups, reverse=True)[:3]

    result = []
    for year, month in recent_months:
        month_df = by_month.get_group((year, month))
        summary = {"Month": f"{month_df['Month_name'].iloc[0]} {year}"}
        for expense, amount in month_df.groupby("Expense")["Amount"].sum().items():
            summary[expense] = num2MB(int(amount)) if short else int(amount)
        result.append(summary)
    return result


def sort_summary(df):
    """Data for the summary cards on the home page."""
    if df.empty:
        return []

    earning = df[df["Expense"] == "Earning"]
    spend = df[df["Expense"] == "Spend"]
    invest = df[df["Expense"] == "Investment"]
    saving = df[df["Expense"] == "Saving"]
    cards = []

    # Best month for income
    if earning.empty:
        cards.append({"head": "₹0", "main": "N/A", "msg": "No income data"})
    else:
        monthly = earning.groupby(["Year", "Month_name"])["Amount"].sum()
        year, month = monthly.idxmax()
        cards.append(
            {
                "head": f"₹{num2MB(monthly.max())}",
                "main": f"{month}'{str(year)[2:]}",
                "msg": "Highest income in a month",
            }
        )

    # Average income over the days that have at least one record
    avg_income = earning["Amount"].sum() / df["Date"].nunique()
    cards.append(
        {
            "head": "Income",
            "main": f"₹{num2MB(avg_income)}",
            "msg": "You earn everyday",
        }
    )

    if not saving.empty:
        avg_saving = saving.groupby("Week")["Amount"].mean().mean()
        cards.append(
            {
                "head": "Saving",
                "main": f"₹{num2MB(avg_saving)}",
                "msg": "You save every week",
            }
        )

    # Share of the monthly income that gets spent
    monthly_earning = earning.groupby("Month")["Amount"].sum().mean()
    monthly_spend = spend.groupby("Month")["Amount"].sum().mean()
    spend_pct = 0
    if monthly_earning > 0 and not spend.empty:
        spend_pct = round(monthly_spend / monthly_earning * 100, 2)
    cards.append(
        {
            "head": "Spend",
            "main": f"{spend_pct}%",
            "msg": "You spend every month",
        }
    )

    # Daily investment split over the minutes in a day
    if invest.empty:
        cards.append({"head": "Invest", "main": "₹0", "msg": "No investment data"})
    else:
        invest_per_min = invest.groupby("Day")["Amount"].sum().mean() / (24 * 60)
        cards.append(
            {
                "head": "Invest",
                "main": f"₹{round(invest_per_min, 2)}",
                "msg": "You invest every minute",
            }
        )
    return cards


def expense_goal(df):
    """Compare the latest month with the one before it, for each expense type."""
    monthly_data = get_monthly_data(df)
    if len(monthly_data) < 2:
        return []
    current, previous = monthly_data[:2]

    goals = []
    for expense in EXPENSE_TYPES:
        new = current.get(expense, 0)
        old = previous.get(expense, 0)
        if new == old:
            status = "unchanged"
        else:
            status = "increased" if new > old else "decreased"

        goals.append(
            {
                "type": expense,
                "status": status,
                # None when there was nothing last month to compare with
                "percent": round(abs((new - old) / old) * 100, 1) if old else None,
                "value": f"₹{num2MB(new)}",
            }
        )
    return goals


# --------------- Chart helpers -----------------


def to_json(fig):
    return json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)


def style_layout(fig, margin=2, top=2, **options):
    """Transparent background and tight margins, so charts blend into the cards."""
    fig.update_layout(
        margin=dict(l=margin, r=margin, t=top, b=margin),
        paper_bgcolor=TRANSPARENT,
        plot_bgcolor=TRANSPARENT,
        **options,
    )


def style_axes(fig, color=TEXT_COLOR, **options):
    axis = dict(title_font_color=color, tickfont_color=color, **options)
    fig.update_xaxes(**axis)
    fig.update_yaxes(**axis)


def style_donut(fig, text, text_size):
    """Shared look of the donut charts, with a label in the hole."""
    fig.update_traces(
        textposition="inside",
        textinfo="percent+label",
        textfont_size=14,
        marker_line=dict(color="#fff", width=2),
    )
    fig.update_layout(
        showlegend=False,
        annotations=[
            dict(
                text=text,
                y=0.5,
                font_size=text_size,
                font_color=TEXT_COLOR,
                showarrow=False,
            )
        ],
    )


# --------------- Home page charts -----------------


def generate_Graph(df):
    """Bar chart per expense type, and a stacked one per note."""
    if df.empty:
        return None, None

    totals = df.groupby("Expense", as_index=False)["Amount"].sum()
    bar = px.bar(
        totals,
        x="Expense",
        y="Amount",
        color="Expense",
        template="plotly_dark",
        height=287,
    )

    note_totals = df.groupby(["Note", "Expense"], as_index=False)["Amount"].sum()
    stack = px.bar(
        note_totals,
        x="Note",
        y="Amount",
        color="Expense",
        barmode="stack",
        template="plotly_dark",
        height=290,
    )
    stack.update_xaxes(tickangle=45)

    for fig in (bar, stack):
        style_layout(fig, top=60, showlegend=False)
        style_axes(fig, HOME_AXIS_COLOR)
    return to_json(bar), to_json(stack)


def makePieChart(df, expense, names, size=240):
    """Donut chart of one expense type, split by the given column."""
    data = df[df["Expense"] == expense]
    if data.empty:
        return None

    fig = px.pie(
        data,
        names=names,
        values="Amount",
        hole=0.5,
        color_discrete_sequence=COLORS,
        height=size,
        width=size,
    )
    style_donut(fig, expense, 16)
    style_layout(fig)
    return to_json(fig)


# --------------- Analysis page charts -----------------


def meraPie(df, names, values, hole=None, hole_text=None, hole_font=10):
    fig = px.pie(
        df,
        names=names,
        values=values,
        hole=hole,
        width=340,
        height=340,
        color_discrete_sequence=COLORS,
    )
    style_donut(fig, hole_text, hole_font)
    style_layout(fig, margin=0, top=0, font_color=TEXT_COLOR)
    return to_json(fig)


def meraBarChart(df, x, y, color=None, x_label=None, height=None, show_xtick=True):
    fig = px.bar(
        df,
        x=x,
        y=y,
        color=color,
        labels={x: x_label or x},
        height=height,
        color_discrete_sequence=COLORS,
    )
    style_layout(fig, showlegend=False, font_color=TEXT_COLOR)
    style_axes(fig, gridcolor=GRID_COLOR, tickangle=0)
    fig.update_xaxes(showticklabels=show_xtick)
    return to_json(fig)


def meraLine(df, x, y, color=None, height=180):
    fig = px.line(
        df, x=x, y=y, color=color, height=height, color_discrete_sequence=COLORS
    )
    style_layout(fig, showlegend=False, font_color=TEXT_COLOR)
    style_axes(fig, gridcolor=GRID_COLOR)
    return to_json(fig)


def meraScatter(df, x, y, color=None, size=None, height=180):
    if size:
        size = df[size].clip(lower=0)  # Plotly rejects negative marker sizes
    fig = px.scatter(
        df,
        x=x,
        y=y,
        color=color,
        size=size,
        height=height,
        color_discrete_sequence=COLORS,
    )
    style_layout(fig, showlegend=False, font_color=TEXT_COLOR)
    style_axes(fig, gridcolor=GRID_COLOR)
    return to_json(fig)


def meraHeatmap(df, x, y, height=None, title=None):
    """Number of transactions for every x and y combination."""
    counts = pd.crosstab(df[x], df[y])
    if counts.empty:
        return None

    fig = px.imshow(
        counts,
        text_auto=True,
        aspect="auto",
        height=height,
        color_continuous_scale="Plasma",
    )
    style_layout(
        fig,
        top=30,
        showlegend=False,
        title_text=title,
        title_x=0.5,
        font_color=TEXT_COLOR,
    )
    style_axes(fig)
    return to_json(fig)


def month_bar(df, height=None):
    # Month is only in the groupby to keep the bars in calendar order
    totals = df.groupby(["Month", "Month_name", "Expense"], as_index=False)[
        "Amount"
    ].sum()
    fig = px.bar(
        totals,
        x="Month_name",
        y="Amount",
        color="Expense",
        text_auto=True,
        labels={"Month_name": "Month"},
        height=height,
        color_discrete_sequence=COLORS,
    )
    # Legend goes on top, aligned to the right
    legend = dict(
        orientation="h",
        yanchor="bottom",
        y=1.02,
        xanchor="right",
        x=1,
        font_color=TEXT_COLOR,
    )
    style_layout(fig, top=30, legend=legend, font_color=TEXT_COLOR)
    style_axes(fig, gridcolor=GRID_COLOR)
    return to_json(fig)


def meraSunburst(df, height=None):
    fig = px.sunburst(
        df,
        path=["Year", "Expense", "Note"],
        values="Amount",
        height=height,
        color_discrete_sequence=COLORS,
    )
    style_layout(fig, margin=1, top=1, showlegend=False, font_color=TEXT_COLOR)
    return to_json(fig)
