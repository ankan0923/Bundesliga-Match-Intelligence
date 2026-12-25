import html
import os
import traceback

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv
from sqlalchemy import create_engine, text, inspect

# ============================================================
# PAGE CONFIG + ENVIRONMENT
# ============================================================
st.set_page_config(
    page_title="Bundesliga Match Intelligence",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="expanded",
)
load_dotenv(override=True)

# ============================================================
# GLASSMORPHISM STYLING
# ============================================================
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');
    html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
    .stApp {
        background:
            radial-gradient(circle at 10% 5%, rgba(230,35,45,.16), transparent 28%),
            radial-gradient(circle at 90% 15%, rgba(40,90,180,.15), transparent 25%),
            linear-gradient(135deg,#080d18 0%,#101827 48%,#0b1220 100%);
        color: #f4f7fb;
    }
    [data-testid="stHeader"] { background: rgba(0,0,0,0); }
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg,rgba(19,29,48,.96),rgba(9,15,27,.98));
        border-right: 1px solid rgba(255,255,255,.10);
    }
    [data-testid="stSidebar"] * { color: #edf2fa; }
    .block-container { padding-top: 1.5rem; padding-bottom: 2.5rem; }
    h1,h2,h3 { color:#f7f9fc !important; letter-spacing:-.4px; }
    p,label,.stMarkdown { color:#d8e0ec; }
    div[data-testid="stMetric"] {
        background:linear-gradient(135deg,rgba(255,255,255,.105),rgba(255,255,255,.035));
        border:1px solid rgba(255,255,255,.14); border-radius:18px;
        padding:17px 18px; box-shadow:0 8px 28px rgba(0,0,0,.18);
        backdrop-filter:blur(14px);
    }
    div[data-testid="stMetricLabel"] { color:#aebbd0 !important; }
    div[data-testid="stMetricValue"] { color:#fff !important; font-weight:800; }
    .glass-card {
        background:linear-gradient(135deg,rgba(255,255,255,.105),rgba(255,255,255,.035));
        border:1px solid rgba(255,255,255,.14); border-radius:18px;
        padding:20px; box-shadow:0 8px 28px rgba(0,0,0,.18);
        backdrop-filter:blur(14px); margin-bottom:14px;
    }
    .eyebrow { color:#ff6872; text-transform:uppercase; font-size:.75rem;
        font-weight:800; letter-spacing:1.6px; }
    .muted { color:#aebbd0; }
    .stSelectbox>div>div,.stMultiSelect>div>div,.stTextInput>div>div {
        background:rgba(255,255,255,.07); border-radius:10px;
    }
    .stButton>button {
        border:1px solid rgba(255,255,255,.2); border-radius:12px;
        background:linear-gradient(90deg,#c7192d,#ed3947);
        color:white; font-weight:700;
    }
    [data-testid="stDataFrame"] {
        border:1px solid rgba(255,255,255,.12); border-radius:12px; overflow:hidden;
    }
    hr { border-color:rgba(255,255,255,.12); }

    /* ---------- Sidebar page navigation (st.navigation) ---------- */
    [data-testid="stSidebarNav"] { padding-top: .5rem; }
    [data-testid="stSidebarNavLink"], [data-testid="stPageLink-NavLink"] {
        border-radius: 10px;
        padding: 8px 14px;
        margin-bottom: 2px;
    }
    [data-testid="stPageLink-NavLink"]:hover,
    [data-testid="stSidebarNavLink"]:hover { background: rgba(255,255,255,.07); }
    [data-testid="stPageLink-NavLink"][aria-current="page"],
    [data-testid="stSidebarNavLink"][aria-current="page"] {
        background: rgba(255,255,255,.14);
        font-weight: 700;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ============================================================
# DATABASE CONNECTION
# .env:
# DATABASE_URL=mysql+pymysql://root:URL_ENCODED_PASSWORD@localhost:3306/bundesliga_db
# ============================================================
@st.cache_resource(show_spinner=False)
def get_engine():

    # First check Streamlit Cloud secrets
    try:
        database_url = st.secrets.get("DATABASE_URL")
    except FileNotFoundError:
        database_url = None

    # Fall back to local .env
    if not database_url:
        database_url = os.getenv("DATABASE_URL", "").strip()

    if not database_url:
        raise ValueError("DATABASE_URL not configured")

    # Support Railway MySQL URL
    if database_url.startswith("mysql://"):
        database_url = database_url.replace(
            "mysql://",
            "mysql+pymysql://",
            1
        )

    return create_engine(
        database_url,
        pool_pre_ping=True,
        pool_recycle=1800,
        pool_size=5,
        max_overflow=10,
        connect_args={"connect_timeout": 10}
    )


@st.cache_data(ttl=60, show_spinner=False)
def read_df(sql_query, params=None):
    with get_engine().connect() as connection:
        return pd.read_sql_query(text(sql_query), connection, params=params or {})


@st.cache_data(ttl=60, show_spinner=False)
def get_table_names():
    return inspect(get_engine()).get_table_names()


@st.cache_data(ttl=60, show_spinner=False)
def get_view_names():
    return inspect(get_engine()).get_view_names()


@st.cache_data(ttl=60, show_spinner=False)
def get_columns(object_name):
    inspector = inspect(get_engine())
    if object_name in inspector.get_table_names():
        return [col["name"] for col in inspector.get_columns(object_name)]
    if object_name in inspector.get_view_names():
        return [col["name"] for col in inspector.get_columns(object_name)]
    return []


def table_or_view_exists(name):
    return name in get_table_names() or name in get_view_names()


def safe_read(sql_query, params=None, section="this section"):
    try:
        return read_df(sql_query, params)
    except Exception as exc:
        st.warning(f"Could not load {section}: {exc}")
        return pd.DataFrame()


def money_or_int(value):
    if value is None or pd.isna(value):
        return "—"
    return f"{value:,.0f}"


def style_plot(fig, height=380):
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(255,255,255,.025)",
        font=dict(color="#e8edf5", family="DM Sans"),
        margin=dict(l=15, r=15, t=45, b=15),
        legend=dict(bgcolor="rgba(0,0,0,0)"),
        xaxis=dict(gridcolor="rgba(255,255,255,.08)", zerolinecolor="rgba(255,255,255,.08)"),
        yaxis=dict(gridcolor="rgba(255,255,255,.08)", zerolinecolor="rgba(255,255,255,.08)"),
    )
    return fig


def page_header(eyebrow, title, subtitle):
    st.markdown(f'<div class="eyebrow">{eyebrow}</div>', unsafe_allow_html=True)
    st.title(title)
    st.caption(subtitle)


def team_logo_html(icon_url, team_name, size=72):
    """Return an <img> tag for a team logo, or a football emoji fallback."""
    if not icon_url or pd.isna(icon_url):
        return f'<div style="font-size:{int(size * 0.6)}px;">⚽</div>'
    safe_url = html.escape(str(icon_url), quote=True)
    safe_name = html.escape(str(team_name), quote=True)
    return (
        f'<img src="{safe_url}" alt="{safe_name}" '
        f'style="height:{size}px;width:{size}px;object-fit:contain;" '
        f'onerror="this.style.display=\'none\'">'
    )


def team_banner(icon_url, team_name, subtitle=""):
    """Glass card showing the team logo and name."""
    st.markdown(
        f"""
        <div class="glass-card" style="display:flex;align-items:center;gap:18px;">
            {team_logo_html(icon_url, team_name, 72)}
            <div>
                <div style="font-size:1.6rem;font-weight:800;color:#fff;">{html.escape(str(team_name))}</div>
                <div class="muted">{html.escape(str(subtitle))}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def get_leagues():
    if not table_or_view_exists("dim_league"):
        return []
    df = safe_read(
        "SELECT league_shortcut FROM dim_league ORDER BY league_shortcut",
        section="league list",
    )
    if df.empty or "league_shortcut" not in df.columns:
        return []
    return df["league_shortcut"].dropna().astype(str).tolist()


def get_seasons(league):
    df = safe_read(
        """
        SELECT DISTINCT season_start_year
        FROM fact_match
        WHERE league_shortcut=:league
        ORDER BY season_start_year
        """,
        {"league": league},
        section="season list",
    )
    if df.empty:
        return []
    return sorted(df["season_start_year"].dropna().astype(int).tolist())


def get_team_name_map():
    df = safe_read(
        "SELECT team_id, team_name FROM dim_team",
        section="team names",
    )
    if df.empty:
        return {}
    return dict(zip(df["team_id"], df["team_name"]))


# ============================================================
# DATABASE STATUS
# ============================================================
try:
    with get_engine().connect() as connection:
        connection.execute(text("SELECT 1"))
except Exception as db_error:
    st.error("Database connection failed.")
    st.exception(db_error)
    st.info(
        "Check that MySQL is running, DATABASE_URL is correct, and PyMySQL is installed "
        "in the same Python environment used to launch Streamlit. URL-encode special "
        "characters in the password (for example, @ becomes %40)."
    )
    st.stop()

# ============================================================
# SIDEBAR + FILTERS
# ============================================================
with st.sidebar:
    st.markdown(
        """
        <div style="text-align:center;padding:8px 0 18px 0;">
          <div style="font-size:2.3rem;">⚽</div>
          <div style="font-size:1.2rem;font-weight:800;letter-spacing:.4px;">BUNDESLIGA</div>
          <div style="font-size:.72rem;color:#9eacc2;letter-spacing:2px;">MATCH INTELLIGENCE</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    nav_slot = st.container()   # page links are filled in below, under the logo
    st.divider()
    st.caption("DATA SOURCE")
    st.markdown("**OpenLigaDB → MySQL**")
    st.caption("BL1 · BL2 · 2010–2025")
    st.caption("Dashboard displays only data currently loaded in your database.")

try:
    leagues = get_leagues()
    if not leagues:
        st.error("No league records found in dim_league.")
        st.stop()
    # BL2 is the default because the currently saved Monte Carlo snapshot
    # is for BL2 2025. Users can still switch to any other loaded league.
    default_league_index = leagues.index("bl2") if "bl2" in leagues else 0

    with st.sidebar:
        selected_league = st.selectbox(
            "League", leagues, index=default_league_index
        )
        seasons = get_seasons(selected_league)
        if not seasons:
            st.warning("No seasons found in fact_match for this league.")
            selected_season = None
        else:
            selected_season = st.selectbox(
                "Season", seasons, index=len(seasons) - 1,
                format_func=lambda year: f"{year}/{year + 1}",
            )
except Exception as setup_error:
    st.error("Could not load the dashboard filters.")
    st.exception(setup_error)
    st.stop()


# ============================================================
# OVERVIEW
# ============================================================
def page_overview():
    page_header(
        "BUNDESLIGA ANALYTICS", "Match Intelligence Hub",
        "A data-driven view of league performance, match outcomes and team strength.",
    )

    summary = safe_read(
        """
        SELECT
            COUNT(*) AS total_matches,
            SUM(CASE WHEN home_goals_ft > away_goals_ft THEN 1 ELSE 0 END) AS home_wins,
            SUM(CASE WHEN home_goals_ft = away_goals_ft THEN 1 ELSE 0 END) AS draws,
            SUM(CASE WHEN home_goals_ft < away_goals_ft THEN 1 ELSE 0 END) AS away_wins,
            SUM(COALESCE(home_goals_ft,0) + COALESCE(away_goals_ft,0)) AS total_goals
        FROM fact_match
        WHERE league_shortcut=:league
          AND season_start_year=:season
          AND is_finished=1
          AND home_goals_ft IS NOT NULL
          AND away_goals_ft IS NOT NULL
        """,
        {"league": selected_league, "season": selected_season},
        "season summary",
    )
    if not summary.empty:
        r = summary.iloc[0]
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Matches", money_or_int(r["total_matches"]))
        c2.metric("Total goals", money_or_int(r["total_goals"]))
        c3.metric("Home wins", money_or_int(r["home_wins"]))
        c4.metric("Draws", money_or_int(r["draws"]))

        outcome = pd.DataFrame({
            "Outcome": ["Home wins", "Draws", "Away wins"],
            "Matches": [
                int(r["home_wins"] or 0),
                int(r["draws"] or 0),
                int(r["away_wins"] or 0),
            ],
        })
        left, right = st.columns(2)
        with left:
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            st.subheader("Match outcome distribution")
            if outcome["Matches"].sum() > 0:
                fig = px.pie(outcome, names="Outcome", values="Matches", hole=.58)
                st.plotly_chart(style_plot(fig, 350), use_container_width=True)
            else:
                st.info("No completed matches are available.")
            st.markdown("</div>", unsafe_allow_html=True)
        with right:
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            st.subheader("Goals by matchday")
            goals = safe_read(
                """
                SELECT matchday,
                       SUM(home_goals_ft + away_goals_ft) AS goals
                FROM fact_match
                WHERE league_shortcut=:league AND season_start_year=:season
                  AND is_finished=1
                  AND home_goals_ft IS NOT NULL AND away_goals_ft IS NOT NULL
                GROUP BY matchday
                ORDER BY matchday
                """,
                {"league": selected_league, "season": selected_season},
                "goals by matchday",
            )
            if not goals.empty:
                fig = px.bar(
                    goals, x="matchday", y="goals",
                    labels={"matchday": "Matchday", "goals": "Goals"},
                )
                st.plotly_chart(style_plot(fig, 350), use_container_width=True)
            else:
                st.info("No matchday goal data available.")
            st.markdown("</div>", unsafe_allow_html=True)

    st.subheader("Latest matches in selected season")
    latest = safe_read(
        """
        SELECT
            match_id,
            kickoff_utc AS match_date,
            matchday,
            home_team_id AS team1_id,
            away_team_id AS team2_id,
            home_goals_ft AS home_goals,
            away_goals_ft AS away_goals
        FROM fact_match
        WHERE league_shortcut=:league AND season_start_year=:season
          AND is_finished=1
        ORDER BY kickoff_utc DESC
        LIMIT 10
        """,
        {"league": selected_league, "season": selected_season},
        "latest matches",
    )
    if not latest.empty:
        name_map = get_team_name_map()
        latest["Home team"] = latest["team1_id"].map(name_map).fillna(latest["team1_id"].astype(str))
        latest["Away team"] = latest["team2_id"].map(name_map).fillna(latest["team2_id"].astype(str))
        latest["Score"] = (
            latest["home_goals"].astype("Int64").astype(str)
            + " - "
            + latest["away_goals"].astype("Int64").astype(str)
        )
        display_cols = ["match_date", "matchday", "Home team", "Score", "Away team"]
        st.dataframe(latest[display_cols], use_container_width=True, hide_index=True)
    else:
        st.info("No completed matches found for this selection.")

# ============================================================
# TIME MACHINE TABLE
# Uses the actual fact_team_match view schema:
# kickoff_utc, team_id, opponent_id, venue, goals_for, goals_against, points
# ============================================================
def page_time_machine():
    page_header(
        "LEAGUE STANDINGS", "Time Machine Table",
        "Reconstruct the standings after any matchday using the fact_team_match view.",
    )
    if not table_or_view_exists("fact_team_match"):
        st.error("The fact_team_match view is missing. Create or restore this view before using this page.")
        st.stop()

    matchdays = safe_read(
        """
        SELECT DISTINCT matchday
        FROM fact_team_match
        WHERE league_shortcut=:league AND season_start_year=:season
          AND goals_for IS NOT NULL AND goals_against IS NOT NULL
        ORDER BY matchday
        """,
        {"league": selected_league, "season": selected_season},
        "available matchdays",
    )
    if matchdays.empty:
        st.info("No completed team-match records found for this season.")
        st.stop()

    md_values = matchdays["matchday"].dropna().astype(int).tolist()
    selected_md = st.slider(
        "Standings through matchday",
        min_value=min(md_values),
        max_value=max(md_values),
        value=max(md_values),
    )
    table = safe_read(
        """
        SELECT
            t.icon_url AS logo,
            t.team_name,
            COUNT(*) AS played,
            SUM(ftm.points) AS points,
            SUM(ftm.goals_for) AS goals_for,
            SUM(ftm.goals_against) AS goals_against,
            SUM(ftm.goals_for)-SUM(ftm.goals_against) AS goal_difference,
            SUM(CASE WHEN ftm.points=3 THEN 1 ELSE 0 END) AS wins,
            SUM(CASE WHEN ftm.points=1 THEN 1 ELSE 0 END) AS draws,
            SUM(CASE WHEN ftm.points=0 THEN 1 ELSE 0 END) AS losses
        FROM fact_team_match ftm
        JOIN dim_team t ON t.team_id=ftm.team_id
        WHERE ftm.league_shortcut=:league
          AND ftm.season_start_year=:season
          AND ftm.matchday<=:matchday
          AND ftm.goals_for IS NOT NULL
          AND ftm.goals_against IS NOT NULL
        GROUP BY t.team_id, t.team_name, t.icon_url
        ORDER BY points DESC, goal_difference DESC, goals_for DESC, t.team_name
        """,
        {"league": selected_league, "season": selected_season, "matchday": selected_md},
        "historical standings",
    )
    if not table.empty:
        table.insert(0, "Position", range(1, len(table) + 1))
        st.caption(f"{selected_league} · {selected_season}/{selected_season + 1} · after matchday {selected_md}")
        st.dataframe(
            table,
            use_container_width=True,
            hide_index=True,
            column_config={
                "logo": st.column_config.ImageColumn("", width="small"),
            },
            column_order=[
                "Position", "logo", "team_name", "played", "points",
                "goals_for", "goals_against", "goal_difference",
                "wins", "draws", "losses",
            ],
        )
    else:
        st.info("No standings could be calculated for this matchday.")

# ============================================================
# TEAM PROFILE
# ============================================================
def page_team_profile():
    page_header(
        "CLUB PERFORMANCE", "Team Profile",
        "Inspect results, scoring patterns and Elo history for an individual club.",
    )
    teams = safe_read(
        """
        SELECT DISTINCT t.team_id, t.team_name, t.icon_url
        FROM dim_team t
        JOIN fact_team_match ftm ON ftm.team_id=t.team_id
        WHERE ftm.league_shortcut=:league AND ftm.season_start_year=:season
        ORDER BY t.team_name
        """,
        {"league": selected_league, "season": selected_season},
        "teams in selected season",
    )
    if teams.empty:
        st.warning("No teams found for this league-season in fact_team_match.")
        st.stop()

    team_label = st.selectbox("Choose team", teams["team_name"].tolist())
    team_row = teams.loc[teams["team_name"] == team_label].iloc[0]
    team_id = int(team_row["team_id"])

    team_banner(
        team_row["icon_url"], team_label,
        f"{selected_league.upper()} · {selected_season}/{selected_season + 1}",
    )

    team_stats = safe_read(
        """
        SELECT
            COUNT(*) AS played,
            COALESCE(SUM(points),0) AS points,
            COALESCE(SUM(goals_for),0) AS goals_for,
            COALESCE(SUM(goals_against),0) AS goals_against,
            SUM(CASE WHEN points=3 THEN 1 ELSE 0 END) AS wins,
            SUM(CASE WHEN points=1 THEN 1 ELSE 0 END) AS draws,
            SUM(CASE WHEN points=0 THEN 1 ELSE 0 END) AS losses
        FROM fact_team_match
        WHERE team_id=:team_id
          AND league_shortcut=:league
          AND season_start_year=:season
          AND goals_for IS NOT NULL
          AND goals_against IS NOT NULL
        """,
        {"team_id": team_id, "league": selected_league, "season": selected_season},
        "team statistics",
    )
    if not team_stats.empty:
        r = team_stats.iloc[0]
        a, b, c, d = st.columns(4)
        a.metric("Points", money_or_int(r["points"]))
        b.metric("Wins", money_or_int(r["wins"]))
        c.metric("Goals scored", money_or_int(r["goals_for"]))
        d.metric("Goals conceded", money_or_int(r["goals_against"]))
        st.caption(
            f"Played: {money_or_int(r['played'])} · "
            f"Draws: {money_or_int(r['draws'])} · Losses: {money_or_int(r['losses'])}"
        )

    recent = safe_read(
        """
        SELECT
            ftm.kickoff_utc AS match_date,
            ftm.matchday,
            ftm.venue,
            opp.icon_url AS opponent_logo,
            opp.team_name AS opponent,
            ftm.goals_for,
            ftm.goals_against,
            ftm.points,
            ftm.result
        FROM fact_team_match ftm
        JOIN dim_team opp ON opp.team_id=ftm.opponent_id
        WHERE ftm.team_id=:team_id
          AND ftm.league_shortcut=:league
          AND ftm.season_start_year=:season
          AND ftm.goals_for IS NOT NULL
          AND ftm.goals_against IS NOT NULL
        ORDER BY ftm.kickoff_utc DESC
        LIMIT 10
        """,
        {"team_id": team_id, "league": selected_league, "season": selected_season},
        "recent team matches",
    )
    st.subheader("Recent 10 matches")
    if not recent.empty:
        recent["Result"] = np.select(
            [recent["points"] == 3, recent["points"] == 1],
            ["W", "D"], default="L",
        )
        st.dataframe(
            recent,
            use_container_width=True,
            hide_index=True,
            column_config={
                "opponent_logo": st.column_config.ImageColumn("", width="small"),
            },
            column_order=[
                "match_date", "matchday", "venue", "opponent_logo", "opponent",
                "goals_for", "goals_against", "points", "Result",
            ],
        )
    else:
        st.info("No completed team-match records are available.")

    elo = safe_read(
        """
        SELECT
            fm.kickoff_utc,
            fm.matchday,
            er.match_id,
            er.rating_before,
            er.rating_after,
            er.k_factor
        FROM elo_rating er
        JOIN fact_match fm ON fm.match_id=er.match_id
        WHERE er.team_id=:team_id
          AND fm.league_shortcut=:league
          AND fm.season_start_year=:season
        ORDER BY fm.kickoff_utc, er.match_id
        """,
        {"team_id": team_id, "league": selected_league, "season": selected_season},
        "Elo history",
    )
    st.subheader("Elo rating trend")
    if not elo.empty:
        fig = px.line(
            elo, x="kickoff_utc", y="rating_after",
            markers=True, hover_data=["matchday", "match_id", "rating_before", "k_factor"],
            labels={"kickoff_utc": "Match date", "rating_after": "Elo rating"},
        )
        st.plotly_chart(style_plot(fig, 390), use_container_width=True)
        st.caption("Elo records are joined to fact_match because league and season are not columns in elo_rating.")
    else:
        st.info("No Elo history found for this team in the selected league-season.")

# ============================================================
# MATCH PREDICTOR
# Uses latest rating_after per team in the selected league-season.
# Does not silently substitute an invented default rating.
# ============================================================
def page_match_predictor():
    page_header(
        "PREDICTIVE ANALYTICS", "Match Predictor",
        "An illustrative Elo-based baseline, not a trained or calibrated prediction model.",
    )
    teams = safe_read(
        """
        SELECT DISTINCT t.team_id, t.team_name, t.icon_url
        FROM dim_team t
        JOIN fact_team_match ftm ON ftm.team_id=t.team_id
        WHERE ftm.league_shortcut=:league AND ftm.season_start_year=:season
        ORDER BY t.team_name
        """,
        {"league": selected_league, "season": selected_season},
        "predictor teams",
    )
    if len(teams) < 2:
        st.warning("At least two teams in the selected league-season are required.")
        st.stop()

    team_names = teams["team_name"].tolist()
    c1, c2 = st.columns(2)
    with c1:
        home_name = st.selectbox("Home team", team_names, index=0)
    with c2:
        away_options = [name for name in team_names if name != home_name]
        away_name = st.selectbox("Away team", away_options, index=0)

    home_row = teams.loc[teams["team_name"] == home_name].iloc[0]
    away_row = teams.loc[teams["team_name"] == away_name].iloc[0]
    home_id = int(home_row["team_id"])
    away_id = int(away_row["team_id"])

    l1, l2 = st.columns(2)
    with l1:
        team_banner(home_row["icon_url"], home_name, "Home")
    with l2:
        team_banner(away_row["icon_url"], away_name, "Away")

    elo_df = safe_read(
        """
        WITH ranked_elo AS (
            SELECT
                er.team_id,
                er.rating_after,
                ROW_NUMBER() OVER (
                    PARTITION BY er.team_id
                    ORDER BY fm.kickoff_utc DESC, er.match_id DESC
                ) AS rn
            FROM elo_rating er
            JOIN fact_match fm ON fm.match_id=er.match_id
            WHERE fm.league_shortcut=:league
              AND fm.season_start_year=:season
              AND er.team_id IN (:home_id, :away_id)
        )
        SELECT team_id, rating_after
        FROM ranked_elo
        WHERE rn=1
        """,
        {
            "league": selected_league,
            "season": selected_season,
            "home_id": home_id,
            "away_id": away_id,
        },
        "latest Elo ratings",
    )
    elo_map = (
        dict(zip(elo_df["team_id"].astype(int), elo_df["rating_after"].astype(float)))
        if not elo_df.empty else {}
    )
    if home_id not in elo_map or away_id not in elo_map:
        missing = []
        if home_id not in elo_map:
            missing.append(home_name)
        if away_id not in elo_map:
            missing.append(away_name)
        st.warning(
            "A valid Elo rating is missing for: " + ", ".join(missing)
            + ". Generate Elo history for both teams before using this predictor. "
            "No default rating is being substituted."
        )
        st.stop()

    home_elo_raw = elo_map[home_id]
    away_elo_raw = elo_map[away_id]
    home_advantage = st.slider("Illustrative home advantage (Elo points)", 0, 150, 60, 5)
    home_elo = home_elo_raw + home_advantage
    away_elo = away_elo_raw

    expected_home_share = 1 / (1 + 10 ** ((away_elo - home_elo) / 400))
    draw_prob = 0.25
    home_prob = expected_home_share * (1 - draw_prob)
    away_prob = (1 - expected_home_share) * (1 - draw_prob)

    st.markdown("### Estimated outcome probabilities")
    a, b, c = st.columns(3)
    a.metric("Home win", f"{home_prob:.1%}")
    b.metric("Draw", f"{draw_prob:.1%}")
    c.metric("Away win", f"{away_prob:.1%}")

    prob_df = pd.DataFrame({
        "Outcome": ["Home win", "Draw", "Away win"],
        "Probability": [home_prob, draw_prob, away_prob],
    })
    fig = px.bar(
        prob_df, x="Outcome", y="Probability",
        text=prob_df["Probability"].map(lambda value: f"{value:.1%}"),
    )
    fig.update_yaxes(tickformat=".0%", range=[0, 1])
    st.plotly_chart(style_plot(fig, 330), use_container_width=True)
    st.caption(
        f"Raw Elo: {home_name} {home_elo_raw:.0f} · {away_name} {away_elo_raw:.0f}. "
        f"Home advantage applied: +{home_advantage}. "
        "The fixed 25% draw share is a transparent heuristic, not a learned probability. "
        "Not suitable for betting or decision-making."
    )

# ============================================================
# TITLE RACE
# ============================================================
def page_title_race():
    page_header(
        "SEASON SIMULATION", "Title Race & Survival",
        "Displays stored Monte Carlo simulation outputs. Probabilities are never fabricated.",
    )
    if not table_or_view_exists("sim_results"):
        st.warning("The sim_results table is not present in this database.")
        st.stop()

    # Clear the cached SQL result on demand so a newly saved simulation
    # appears immediately without waiting for the 60-second cache expiry.
    refresh_col, info_col = st.columns([1, 3])
    with refresh_col:
        if st.button("Refresh simulation data", key="refresh_title_race"):
            read_df.clear()
            st.rerun()
    with info_col:
        st.caption(
            f"Current filter: {selected_league.upper()} · {selected_season}. "
            "Choose BL2 / 2025 to view the snapshots currently saved in your database."
        )

    sims = safe_read(
        """
        SELECT
            sr.league_shortcut,
            sr.season_start_year,
            sr.as_of_matchday,
            sr.team_id,
            t.team_name,
            t.icon_url AS logo,
            sr.expected_points,
            sr.p_title,
            sr.p_top4,
            sr.p_relegation,
            sr.n_sims,
            sr.run_at
        FROM sim_results sr
        LEFT JOIN dim_team t ON t.team_id=sr.team_id
        WHERE sr.league_shortcut=:league
          AND sr.season_start_year=:season
        ORDER BY sr.as_of_matchday, sr.p_title DESC
        """,
        {"league": selected_league, "season": int(selected_season)},
        "simulation results",
    )
    if not sims.empty:
        sims["team_name"] = sims["team_name"].where(
            sims["team_name"].notna(), sims["team_id"].astype(str)
        )

    if sims.empty:
        st.info("No simulation results are stored for this league-season.")
        st.caption("Run and save the Monte Carlo simulation for this league and season, then refresh the page.")
    else:
        available_days = sorted(sims["as_of_matchday"].dropna().astype(int).unique().tolist())
        chosen_day = st.selectbox(
            "Simulation snapshot (matchday)",
            available_days,
            index=len(available_days) - 1,
        )
        snapshot = sims[sims["as_of_matchday"] == chosen_day].copy()
        if not snapshot.empty:
            snapshot = snapshot.sort_values("p_title", ascending=False)
            last_run = pd.to_datetime(snapshot["run_at"], errors="coerce").max()
            n_sims_values = snapshot["n_sims"].dropna().unique().tolist()
            st.caption(
                f"{selected_league} · {selected_season}/{selected_season + 1} · "
                f"after matchday {chosen_day} · "
                f"{int(n_sims_values[0]):,} simulations"
                if n_sims_values else f"Snapshot after matchday {chosen_day}"
            )
            if pd.notna(last_run):
                st.caption(f"Simulation run: {last_run}")
            st.dataframe(
                snapshot[
                    ["logo", "team_name", "expected_points", "p_title", "p_top4", "p_relegation", "n_sims"]
                ].rename(columns={
                    "team_name": "Team",
                    "expected_points": "Expected points",
                    "p_title": "Title probability",
                    "p_top4": "Top-four probability",
                    "p_relegation": "Relegation probability",
                    "n_sims": "Simulations",
                }),
                use_container_width=True,
                hide_index=True,
                column_config={
                    "logo": st.column_config.ImageColumn("", width="small"),
                },
            )
            probability_df = snapshot.melt(
                id_vars="team_name",
                value_vars=["p_title", "p_top4", "p_relegation"],
                var_name="Metric",
                value_name="Probability",
            )
            probability_df["Metric"] = probability_df["Metric"].map({
                "p_title": "Title",
                "p_top4": "Top four",
                "p_relegation": "Relegation",
            })
            fig = px.bar(
                probability_df,
                x="team_name",
                y="Probability",
                color="Metric",
                barmode="group",
                labels={"team_name": "Team", "Probability": "Probability"},
            )
            fig.update_yaxes(tickformat=".0%", range=[0, 1])
            st.plotly_chart(style_plot(fig, 440), use_container_width=True)

# ============================================================
# HOME ADVANTAGE LAB
# ============================================================
def page_home_advantage():
    page_header(
        "MATCH DYNAMICS", "Home Advantage Lab",
        "Compare home and away outcomes using completed matches and full-time goal columns.",
    )
    df = safe_read(
        """
        SELECT
            COUNT(*) AS matches,
            SUM(CASE WHEN home_goals_ft > away_goals_ft THEN 1 ELSE 0 END) AS home_wins,
            SUM(CASE WHEN home_goals_ft = away_goals_ft THEN 1 ELSE 0 END) AS draws,
            SUM(CASE WHEN home_goals_ft < away_goals_ft THEN 1 ELSE 0 END) AS away_wins,
            AVG(home_goals_ft) AS avg_home_goals,
            AVG(away_goals_ft) AS avg_away_goals
        FROM fact_match
        WHERE league_shortcut=:league
          AND season_start_year=:season
          AND is_finished=1
          AND home_goals_ft IS NOT NULL
          AND away_goals_ft IS NOT NULL
        """,
        {"league": selected_league, "season": selected_season},
        "home advantage summary",
    )
    if not df.empty and int(df.iloc[0]["matches"] or 0) > 0:
        r = df.iloc[0]
        total = int(r["matches"])
        a, b, c = st.columns(3)
        a.metric("Home win rate", f"{(r['home_wins'] or 0) / total:.1%}")
        b.metric("Draw rate", f"{(r['draws'] or 0) / total:.1%}")
        c.metric("Away win rate", f"{(r['away_wins'] or 0) / total:.1%}")
        compare = pd.DataFrame({
            "Venue": ["Home", "Away"],
            "Average goals": [r["avg_home_goals"], r["avg_away_goals"]],
        })
        fig = px.bar(compare, x="Venue", y="Average goals", text_auto=".2f")
        st.plotly_chart(style_plot(fig, 340), use_container_width=True)
    else:
        st.info("No completed match data available for this selection.")

    by_season = safe_read(
        """
        SELECT
            season_start_year,
            COUNT(*) AS matches,
            AVG(CASE WHEN home_goals_ft > away_goals_ft THEN 1.0 ELSE 0.0 END) AS home_win_rate,
            AVG(CASE WHEN home_goals_ft = away_goals_ft THEN 1.0 ELSE 0.0 END) AS draw_rate,
            AVG(CASE WHEN home_goals_ft < away_goals_ft THEN 1.0 ELSE 0.0 END) AS away_win_rate
        FROM fact_match
        WHERE league_shortcut=:league
          AND is_finished=1
          AND home_goals_ft IS NOT NULL
          AND away_goals_ft IS NOT NULL
        GROUP BY season_start_year
        ORDER BY season_start_year
        """,
        {"league": selected_league},
        "home advantage season trend",
    )
    if not by_season.empty:
        fig = px.line(
            by_season,
            x="season_start_year",
            y=["home_win_rate", "draw_rate", "away_win_rate"],
            markers=True,
            labels={
                "value": "Rate",
                "season_start_year": "Season start year",
                "variable": "Outcome",
            },
        )
        fig.update_yaxes(tickformat=".0%")
        st.subheader("Outcome rates across loaded seasons")
        st.plotly_chart(style_plot(fig, 400), use_container_width=True)

# ============================================================
# MODEL REPORT CARD
# Reads saved held-out evaluation and calibration summaries.
# ============================================================
def page_model_report_card():
    page_header(
        "MODEL EVALUATION", "Model Report Card",
        "Compare Poisson and Dixon-Coles goal models using held-out match predictions from 2019–2025.",
    )

    # --------------------------------------------------------
    # 1. OVERALL EVALUATION METRICS
    # --------------------------------------------------------
    st.markdown("## 1. Model performance")

    if not table_or_view_exists("model_evaluation_summary"):
        st.warning("model_evaluation_summary is not available. Create and populate this table first.")
        evaluation_summary = pd.DataFrame()
    else:
        evaluation_summary = safe_read(
            """
            SELECT model_name, evaluation_period, evaluation_split,
                   matches, accuracy, brier_score, log_loss, run_at
            FROM model_evaluation_summary
            WHERE evaluation_period=:period AND evaluation_split=:split
            ORDER BY model_name
            """,
            {"period": "2019-2025", "split": "test"},
            "saved model evaluation summary",
        )

    if evaluation_summary.empty:
        st.info("No saved evaluation summary exists for the 2019–2025 test period.")
    else:
        for _, model in evaluation_summary.iterrows():
            st.markdown(f"### {model['model_name']}")
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Test matches", f"{int(model['matches']):,}")
            c2.metric("Accuracy", f"{float(model['accuracy']):.2%}")
            c3.metric("Multiclass Brier", f"{float(model['brier_score']):.6f}")
            c4.metric("Log loss", f"{float(model['log_loss']):.6f}")

        st.subheader("Model comparison")
        comparison = evaluation_summary[[
            "model_name", "matches", "accuracy", "brier_score", "log_loss"
        ]].rename(columns={
            "model_name": "Model", "matches": "Test matches",
            "accuracy": "Accuracy", "brier_score": "Brier score",
            "log_loss": "Log loss",
        })
        st.dataframe(comparison, use_container_width=True, hide_index=True)
        st.caption(
            "Higher accuracy is better. Lower multiclass Brier score and lower log loss are better. "
            "The multiclass Brier score uses the three Home/Draw/Away probabilities."
        )

        if len(evaluation_summary) >= 2:
            best_acc = evaluation_summary.loc[evaluation_summary["accuracy"].idxmax(), "model_name"]
            best_brier = evaluation_summary.loc[evaluation_summary["brier_score"].idxmin(), "model_name"]
            best_loss = evaluation_summary.loc[evaluation_summary["log_loss"].idxmin(), "model_name"]
            st.subheader("Metric leaders")
            a, b, c = st.columns(3)
            a.metric("Best accuracy", str(best_acc))
            b.metric("Best Brier score", str(best_brier))
            c.metric("Best log loss", str(best_loss))

    # --------------------------------------------------------
    # 2. CALIBRATION SUMMARY / ECE
    # --------------------------------------------------------
    st.divider()
    st.markdown("## 2. Probability calibration")
    st.write(
        "Expected Calibration Error (ECE) compares predicted probabilities with observed outcome frequencies. "
        "A lower ECE indicates better calibration; the value depends on the binning method."
    )

    if not table_or_view_exists("model_calibration_summary"):
        st.warning("model_calibration_summary is not available.")
        calibration_summary = pd.DataFrame()
    else:
        calibration_summary = safe_read(
            """
            SELECT model_name, evaluation_period, evaluation_split,
                   outcome, ece, n_bins, run_at
            FROM model_calibration_summary
            WHERE evaluation_period=:period AND evaluation_split=:split
            ORDER BY outcome, model_name
            """,
            {"period": "2019-2025", "split": "test"},
            "saved calibration summary",
        )

    if calibration_summary.empty:
        st.info("No saved calibration summary exists for the 2019–2025 test period.")
    else:
        calibration_summary["ece"] = pd.to_numeric(calibration_summary["ece"], errors="coerce")
        calibration_summary = calibration_summary.dropna(subset=["ece"])
        if not calibration_summary.empty:
            fig = px.bar(
                calibration_summary,
                x="outcome", y="ece", color="model_name", barmode="group",
                text=calibration_summary["ece"].map(lambda x: f"{x:.4f}"),
                labels={"outcome": "Outcome", "ece": "Expected Calibration Error", "model_name": "Model"},
            )
            fig.update_layout(yaxis_title="ECE (lower is better)", xaxis_title="Match outcome")
            st.plotly_chart(style_plot(fig, 380), use_container_width=True)
            st.subheader("Calibration summary table")
            display_cal = calibration_summary[["model_name", "outcome", "ece", "n_bins"]].rename(columns={
                "model_name": "Model", "outcome": "Outcome", "ece": "ECE", "n_bins": "Bins"
            })
            st.dataframe(display_cal, use_container_width=True, hide_index=True)

    # --------------------------------------------------------
    # 3. RELIABILITY DIAGRAMS FROM MATCH-LEVEL PREDICTIONS
    # --------------------------------------------------------
    st.divider()
    st.markdown("## 3. Reliability diagrams")
    st.write(
        "Each chart compares the mean predicted probability in each bin with the observed frequency "
        "of that outcome. The diagonal represents perfect calibration."
    )

    reliability_models = {
        "Poisson": "Poisson Elo Goal Model",
        "Dixon-Coles": "Dixon-Coles Elo Goal Model Final",
    }

    if not table_or_view_exists("prediction_evaluation"):
        st.warning("prediction_evaluation is not available; reliability diagrams cannot be drawn.")
    else:
        reliability_data = safe_read(
            """
            SELECT match_id, actual_outcome, p_home, p_draw, p_away, split, model_name
            FROM prediction_evaluation
            WHERE split=:split
              AND model_name IN (:poisson_model, :dc_model)
            """,
            {
                "split": "test",
                "poisson_model": "Poisson Elo Goal Model",
                "dc_model": "Dixon-Coles Elo Goal Model Final",
            },
            "match-level reliability predictions",
        )

        if reliability_data.empty:
            st.info("No final Poisson or Dixon-Coles test predictions were found.")
        else:
            probability_columns = ["p_home", "p_draw", "p_away"]
            for col in probability_columns:
                reliability_data[col] = pd.to_numeric(reliability_data[col], errors="coerce")

            outcome_map = {
                "home": 0, "h": 0, "1": 0,
                "draw": 1, "d": 1, "x": 1,
                "away": 2, "a": 2, "2": 2,
            }
            reliability_data["actual_class"] = (
                reliability_data["actual_outcome"].astype(str).str.strip().str.lower().map(outcome_map)
            )
            reliability_data = reliability_data.dropna(
                subset=["actual_class", "p_home", "p_draw", "p_away"]
            ).copy()

            if not reliability_data.empty:
                probs = reliability_data[probability_columns].to_numpy(dtype=float)
                valid = (
                    np.isfinite(probs).all(axis=1)
                    & (probs >= 0).all(axis=1)
                    & (probs <= 1).all(axis=1)
                    & (np.abs(probs.sum(axis=1) - 1) <= 0.02)
                )
                reliability_data = reliability_data.loc[valid].copy()
                reliability_data["actual_class"] = reliability_data["actual_class"].astype(int)

            if reliability_data.empty:
                st.warning("No valid prediction rows are available for reliability diagrams.")
            else:
                outcome_specs = {
                    "Home": ("p_home", 0),
                    "Draw": ("p_draw", 1),
                    "Away": ("p_away", 2),
                }
                for outcome_name, (probability_column, class_index) in outcome_specs.items():
                    st.subheader(f"{outcome_name} outcome")
                    fig = go.Figure()
                    fig.add_trace(go.Scatter(
                        x=[0, 1], y=[0, 1], mode="lines",
                        name="Perfect calibration", line=dict(dash="dash", width=2),
                    ))

                    for display_name, source_model in reliability_models.items():
                        model_data = reliability_data[
                            reliability_data["model_name"] == source_model
                        ].copy()
                        if model_data.empty:
                            continue
                        model_data["predicted"] = model_data[probability_column]
                        model_data["observed"] = (model_data["actual_class"] == class_index).astype(int)
                        model_data["bin"] = pd.cut(
                            model_data["predicted"], bins=np.linspace(0, 1, 11),
                            include_lowest=True, duplicates="drop",
                        )
                        curve = model_data.groupby("bin", observed=False).agg(
                            mean_predicted=("predicted", "mean"),
                            observed_frequency=("observed", "mean"),
                            matches=("observed", "size"),
                        ).dropna().reset_index()
                        if curve.empty:
                            continue
                        fig.add_trace(go.Scatter(
                            x=curve["mean_predicted"], y=curve["observed_frequency"],
                            mode="lines+markers", name=display_name,
                            customdata=curve[["matches"]],
                            hovertemplate=(
                                "Predicted: %{x:.3f}<br>Observed: %{y:.3f}<br>"
                                "Matches: %{customdata[0]}<extra></extra>"
                            ),
                        ))

                    fig.update_layout(
                        xaxis_title="Mean predicted probability",
                        yaxis_title="Observed outcome frequency",
                    )
                    fig.update_xaxes(range=[0, 1], tickformat=".0%")
                    fig.update_yaxes(range=[0, 1], tickformat=".0%")
                    st.plotly_chart(style_plot(fig, 390), use_container_width=True)

    # --------------------------------------------------------
    # 4. METHODOLOGY / INTERPRETATION
    # --------------------------------------------------------
    st.divider()
    st.markdown("## 4. Evaluation methodology")
    st.markdown(
        """
        - **Training period:** 2010–2018.
        - **Held-out test period:** 2019–2025.
        - **Test sample:** 4,284 completed matches.
        - **Poisson model:** predicts home and away goals from pre-match Elo difference.
        - **Dixon-Coles model:** applies a low-score dependence adjustment to the Poisson score matrix.
        - **Brier score and log loss:** evaluate the complete Home/Draw/Away probability distribution.
        - **ECE:** calculated separately for Home, Draw and Away using 10 probability bins.

        The models are close in overall performance. Poisson has a marginally lower Brier score, while
        Dixon-Coles has a marginally lower log loss. Calibration varies by outcome, so neither model
        should be described as universally superior based on these results alone.
        """
    )
    st.caption(
        "Sources: model_evaluation_summary, model_calibration_summary and prediction_evaluation. "
        "Only stored held-out test predictions are used; no evaluation metrics are fabricated."
    )

# ============================================================
# DATA HEALTH
# ============================================================
def page_data_health():
    page_header(
        "PIPELINE MONITORING", "Data Health",
        "Inspect database objects, ETL execution logs, data-quality checks and standings validation.",
    )
    st.subheader("Database connection")
    st.success("Connected to MySQL using DATABASE_URL and PyMySQL.")

    tables = get_table_names()
    views = get_view_names()
    a, b = st.columns(2)
    a.metric("Tables", len(tables))
    b.metric("Views", len(views))
    with st.expander("Database objects", expanded=True):
        st.write("Tables:", ", ".join(tables) if tables else "None")
        st.write("Views:", ", ".join(views) if views else "None")

    st.subheader("Core data volumes")
    count_rows = []
    for object_name in [
        "dim_league", "dim_team", "dim_venue", "fact_match", "fact_goal",
        "elo_rating", "table_validation", "dq_results", "sim_results", "etl_run_log",
        "prediction_evaluation", "model_evaluation_summary", "model_calibration_summary",
    ]:
        if table_or_view_exists(object_name):
            count_df = safe_read(
                f"SELECT COUNT(*) AS row_count FROM `{object_name}`",
                section=f"{object_name} row count",
            )
            if not count_df.empty:
                count_rows.append({"Database object": object_name, "Rows": int(count_df.iloc[0]["row_count"])})
        else:
            count_rows.append({"Database object": object_name, "Rows": "Not created"})
    if count_rows:
        st.dataframe(pd.DataFrame(count_rows), use_container_width=True, hide_index=True)

    for table_name in ["etl_run_log", "dq_results", "table_validation"]:
        st.subheader(table_name)
        if table_or_view_exists(table_name):
            data = safe_read(
                f"SELECT * FROM `{table_name}` LIMIT 200",
                section=table_name,
            )
            if not data.empty:
                st.dataframe(data, use_container_width=True, hide_index=True)
            else:
                st.info(f"{table_name} exists but contains no rows.")
        else:
            st.info(f"{table_name} has not been created yet.")

# ============================================================
# PAGE NAVIGATION (native Streamlit sidebar navigation)
# Requires Streamlit 1.36 or newer.
# ============================================================
pages = [
    st.Page(page_overview, title="Overview", default=True),
    st.Page(page_time_machine, title="Time Machine Table"),
    st.Page(page_team_profile, title="Team Profile"),
    st.Page(page_match_predictor, title="Match Predictor"),
    st.Page(page_title_race, title="Title Race"),
    st.Page(page_home_advantage, title="Home Advantage Lab"),
    st.Page(page_model_report_card, title="Model Report Card"),
    st.Page(page_data_health, title="Data Health"),
]
current_page = st.navigation(pages, position="hidden")
with nav_slot:
    for _p in pages:
        st.page_link(_p, label=_p.title)

if selected_season is None and current_page.title != "Data Health":
    st.warning("There are no seasons loaded for this league. Select another league or load match data.")
    st.stop()

current_page.run()

# ============================================================
# FOOTER
# ============================================================
st.divider()
st.markdown(
    '<div style="text-align:center;color:#8d9bb0;font-size:.78rem;">'
    'BUNDESLIGA MATCH INTELLIGENCE · SQL + PYTHON + ELO + MONTE CARLO'
    '</div>',
    unsafe_allow_html=True,)
st.sidebar.caption("Design By - Ankan Chowdhury")

