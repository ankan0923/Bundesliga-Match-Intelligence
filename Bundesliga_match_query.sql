-- Create the database for the Bundesliga project
create database bundesliga_db;
-- Select the database to work in
use bundesliga_db;
-- Confirm which database is currently selected
select database();

-- dim_league: one row per league (tier 1 or 2)
CREATE TABLE dim_league (
    league_shortcut VARCHAR(10) PRIMARY KEY,
    league_name VARCHAR(100) NOT NULL,
    tier SMALLINT NOT NULL,
    CHECK (tier IN (1, 2)));

-- Insert the two leagues: 1. Bundesliga and 2. Bundesliga
INSERT INTO dim_league
VALUES
('bl1', '1. Bundesliga', 1),
('bl2', '2. Bundesliga', 2);

-- dim_team: team names and icon links
CREATE TABLE dim_team (
    team_id INT PRIMARY KEY,
    team_name VARCHAR(100) NOT NULL,
    short_name VARCHAR(50),
    icon_url VARCHAR(300));

-- dim_venue: stadium and city of each venue
CREATE TABLE dim_venue (
    venue_id INT PRIMARY KEY,
    city VARCHAR(100),
    stadium VARCHAR(150));

-- fact_match: one row per match with teams, scores, attendance and venue
CREATE TABLE fact_match (
    match_id INT PRIMARY KEY,
    league_shortcut VARCHAR(10) NOT NULL,
    season_start_year SMALLINT NOT NULL,
    matchday SMALLINT NOT NULL,
    kickoff_utc DATETIME NOT NULL,
    home_team_id INT NOT NULL,
    away_team_id INT NOT NULL,
    home_goals_ht SMALLINT,
    away_goals_ht SMALLINT,
    home_goals_ft SMALLINT,
    away_goals_ft SMALLINT,
    is_finished BOOLEAN NOT NULL,
    attendance INT,
    venue_id INT,
    last_update_utc DATETIME,
    FOREIGN KEY (league_shortcut)
        REFERENCES dim_league(league_shortcut),

    FOREIGN KEY (home_team_id)
        REFERENCES dim_team(team_id),

    FOREIGN KEY (away_team_id)
        REFERENCES dim_team(team_id),

    FOREIGN KEY (venue_id)
        REFERENCES dim_venue(venue_id),

    CHECK (home_team_id <> away_team_id),
    UNIQUE (
        league_shortcut,
        season_start_year,
        home_team_id,
        away_team_id));

-- fact_goal: one row per goal with minute, scorer and score after the goal
CREATE TABLE fact_goal (
    goal_id INT PRIMARY KEY,
    match_id INT NOT NULL,
    minute SMALLINT,
    scorer_id INT,
    scorer_name VARCHAR(100),
    score_home_after SMALLINT NOT NULL,
    score_away_after SMALLINT NOT NULL,
    is_penalty BOOLEAN NOT NULL,
    is_own_goal BOOLEAN NOT NULL,
    is_overtime BOOLEAN NOT NULL,

    FOREIGN KEY (match_id)
        REFERENCES fact_match(match_id));

-- table_validation: official points compared with computed points
CREATE TABLE table_validation (
    league_shortcut VARCHAR(10),
    season_start_year SMALLINT,
    team_id INT,
    official_points INT NOT NULL,
    computed_points INT NOT NULL,
    points_diff INT NOT NULL,
    PRIMARY KEY (
        league_shortcut,
        season_start_year,
        team_id),
    FOREIGN KEY (league_shortcut)
        REFERENCES dim_league(league_shortcut),
    FOREIGN KEY (team_id)
        REFERENCES dim_team(team_id));
        
-- elo_rating: Elo rating of each team before and after every match
CREATE TABLE elo_rating (
    team_id INT NOT NULL,
    match_id INT NOT NULL,
    rating_before DECIMAL(8,2) NOT NULL,
    rating_after DECIMAL(8,2) NOT NULL,
    k_factor DECIMAL(8,2) NOT NULL,
    PRIMARY KEY (team_id, match_id),
    FOREIGN KEY (team_id)
        REFERENCES dim_team(team_id),
    FOREIGN KEY (match_id)
        REFERENCES fact_match(match_id));  
        
-- sim_results: simulated expected points, title, top 4 and relegation chances
CREATE TABLE sim_results (
    league_shortcut VARCHAR(10),
    season_start_year SMALLINT,
    as_of_matchday SMALLINT,
    team_id INT,
    expected_points DECIMAL(5,1) NOT NULL,
    p_title DECIMAL(5,4) NOT NULL,
    p_top4 DECIMAL(5,4) NOT NULL,
    p_relegation DECIMAL(5,4) NOT NULL,
    n_sims INT NOT NULL,
    run_at DATETIME NOT NULL,

    PRIMARY KEY (
        league_shortcut,
        season_start_year,
        as_of_matchday,
        team_id));    
        
-- etl_run_log: status and row counts of each ETL pipeline run
CREATE TABLE etl_run_log (
    run_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    pipeline_step VARCHAR(100) NOT NULL,
    started_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    finished_at DATETIME,
    status VARCHAR(20) NOT NULL,
    rows_extracted INT,
    rows_loaded INT,
    watermark TEXT,
    error_message TEXT,
    CHECK (status IN ('RUNNING', 'SUCCESS', 'FAILED')));    
    
-- dq_results: results of data quality checks for each ETL run
CREATE TABLE dq_results (
    check_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    run_id BIGINT,
    rule_name VARCHAR(150) NOT NULL,
    table_name VARCHAR(100) NOT NULL,
    severity VARCHAR(10) NOT NULL,
    passed BOOLEAN NOT NULL,
    failed_rows INT NOT NULL DEFAULT 0,
    checked_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (run_id)
        REFERENCES etl_run_log(run_id),
    CHECK (severity IN ('ERROR', 'WARN'))); 
    
-- prediction_evaluation: predicted probabilities and actual outcome per match
CREATE TABLE IF NOT EXISTS prediction_evaluation (
    match_id INT NOT NULL,
    actual_outcome VARCHAR(10) NOT NULL,
    p_home DECIMAL(10,8) NOT NULL,
    p_draw DECIMAL(10,8) NOT NULL,
    p_away DECIMAL(10,8) NOT NULL,
    split VARCHAR(20) NOT NULL,
    model_name VARCHAR(100) NOT NULL,

    PRIMARY KEY (match_id, model_name, split),

    CHECK (p_home >= 0 AND p_home <= 1),
    CHECK (p_draw >= 0 AND p_draw <= 1),
    CHECK (p_away >= 0 AND p_away <= 1));    

-- Show the structure of prediction_evaluation
DESCRIBE prediction_evaluation; 

-- Count the rows in prediction_evaluation
SELECT COUNT(*) AS total_predictions
FROM prediction_evaluation;

-- model_evaluation_summary: accuracy, Brier score and log loss of each model
CREATE TABLE IF NOT EXISTS model_evaluation_summary (
    model_name VARCHAR(120) NOT NULL,
    evaluation_period VARCHAR(20) NOT NULL,
    evaluation_split VARCHAR(20) NOT NULL,
    matches INT NOT NULL,
    accuracy DECIMAL(8,5),
    brier_score DECIMAL(10,6),
    log_loss DECIMAL(10,6),
    run_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (
        model_name,
        evaluation_period,
        evaluation_split));

-- model_calibration_summary: expected calibration error (ECE) per outcome
CREATE TABLE IF NOT EXISTS model_calibration_summary (
    model_name VARCHAR(120) NOT NULL,
    evaluation_period VARCHAR(20) NOT NULL,
    evaluation_split VARCHAR(20) NOT NULL,
    outcome VARCHAR(10) NOT NULL,
    ece DECIMAL(10,6),
    n_bins INT NOT NULL,
    run_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (
        model_name,
        evaluation_period,
        evaluation_split,
        outcome));
        
-- Check that model_evaluation_summary exists
SHOW TABLES LIKE 'model_evaluation_summary';
-- Check that model_calibration_summary exists
SHOW TABLES LIKE 'model_calibration_summary';

-- Show the structure of model_evaluation_summary
DESCRIBE model_evaluation_summary;
-- Show the structure of model_calibration_summary
DESCRIBE model_calibration_summary;   
     
-- Count the rows in the main dimension and fact tables
SELECT 'dim_league' AS table_name, COUNT(*) AS total_rows FROM dim_league
UNION ALL
SELECT 'dim_team', COUNT(*) FROM dim_team
UNION ALL
SELECT 'dim_venue', COUNT(*) FROM dim_venue
UNION ALL
SELECT 'fact_match', COUNT(*) FROM fact_match
UNION ALL
SELECT 'fact_goal', COUNT(*) FROM fact_goal;

-- ===== Execute the following SQL queries =====
-- 1. Rebuild the final table of every season from fact_match only (3 points for a win, 1 for a draw). Rank by points, goal difference, goals scored. List each champion.Page 6
WITH team_matches AS (
    -- Home team performance
    SELECT
        league_shortcut,
        season_start_year,
        home_team_id AS team_id,
        home_goals_ft AS goals_for,
        away_goals_ft AS goals_against,
        CASE
            WHEN home_goals_ft > away_goals_ft THEN 3
            WHEN home_goals_ft = away_goals_ft THEN 1
            ELSE 0
        END AS points
    FROM fact_match
    WHERE is_finished = 1
      AND home_goals_ft IS NOT NULL
      AND away_goals_ft IS NOT NULL

    UNION ALL
    -- Away team performance
    SELECT
        league_shortcut,
        season_start_year,
        away_team_id AS team_id,
        away_goals_ft AS goals_for,
        home_goals_ft AS goals_against,

        CASE
            WHEN away_goals_ft > home_goals_ft THEN 3
            WHEN away_goals_ft = home_goals_ft THEN 1
            ELSE 0
        END AS points

    FROM fact_match
    WHERE is_finished = 1
      AND home_goals_ft IS NOT NULL
      AND away_goals_ft IS NOT NULL),

standings AS (
    SELECT
        league_shortcut,
        season_start_year,
        team_id,
        SUM(points) AS total_points,
        SUM(goals_for) AS goals_scored,
        SUM(goals_against) AS goals_conceded,
        SUM(goals_for - goals_against) AS goal_difference

    FROM team_matches
    GROUP BY
        league_shortcut,
        season_start_year,
        team_id),

ranked_standings AS (
    SELECT *,
        ROW_NUMBER() OVER (
            PARTITION BY league_shortcut, season_start_year
            ORDER BY
                total_points DESC,
                goal_difference DESC,
                goals_scored DESC,
                team_id ASC) AS league_position
    FROM standings)

SELECT
    league_shortcut,
    season_start_year,
    team_id,
    total_points,
    goals_scored,
    goals_conceded,
    goal_difference,
    league_position
FROM ranked_standings
ORDER BY
    season_start_year,
    league_shortcut,
    league_position;

-- 2. Home win %, draw % and away win % per season. Which season had the lowest home win rate?
SELECT
    league_shortcut,
    season_start_year,
    COUNT(*) AS total_matches,
    ROUND(100.0 * SUM(home_goals_ft > away_goals_ft) / COUNT(*),2) AS home_win_pct,
    ROUND(100.0 * SUM(home_goals_ft = away_goals_ft) / COUNT(*),2) AS draw_pct,
    ROUND(100.0 * SUM(home_goals_ft < away_goals_ft) / COUNT(*),2) AS away_win_pct
FROM fact_match
WHERE is_finished = 1
  AND home_goals_ft IS NOT NULL
  AND away_goals_ft IS NOT NULL
GROUP BY
    league_shortcut,
    season_start_year
ORDER BY home_win_pct asc; 

-- 3. Compare the home win rate in 2020/21 (matches with attendance 0 or NULL) with the seasons before and after.
SELECT
    league_shortcut,
    season_start_year,
    COUNT(*) AS total_matches,
    SUM(home_goals_ft > away_goals_ft) AS home_wins,
    ROUND(100.0 * SUM(home_goals_ft > away_goals_ft) / COUNT(*),2) AS home_win_pct
FROM fact_match
WHERE season_start_year IN (2019, 2020, 2021)
  AND is_finished = 1
  AND home_goals_ft IS NOT NULL
  AND away_goals_ft IS NOT NULL

  -- Apply attendance filter only to 2020/21
  AND (
      season_start_year <> 2020
      OR attendance = 0
      OR attendance IS NULL)
GROUP BY
    league_shortcut,
    season_start_year
ORDER BY
    league_shortcut,
    season_start_year;

-- 4. Goals per match per season; goals by 15-minute bucket (CASE on minute).
SELECT
    league_shortcut,
    season_start_year,
    COUNT(*) AS total_matches,
    SUM(home_goals_ft + away_goals_ft) AS total_goals,
    ROUND(AVG(home_goals_ft + away_goals_ft),2) AS goals_per_match
FROM fact_match

WHERE is_finished = 1
  AND home_goals_ft IS NOT NULL
  AND away_goals_ft IS NOT NULL

GROUP BY 1,2 ORDER BY 1,2;
    
-- goals by 15-minute bucket (CASE on minute).    
SELECT
    CASE
        WHEN minute BETWEEN 1 AND 15 THEN '01-15'
        WHEN minute BETWEEN 16 AND 30 THEN '16-30'
        WHEN minute BETWEEN 31 AND 45 THEN '31-45'
        WHEN minute BETWEEN 46 AND 60 THEN '46-60'
        WHEN minute BETWEEN 61 AND 75 THEN '61-75'
        WHEN minute BETWEEN 76 AND 90 THEN '76-90'
        WHEN minute > 90 THEN '90+'
        ELSE 'Unknown'
    END AS minute_bucket,
    COUNT(*) AS total_goals
FROM fact_goal
GROUP BY minute_bucket
ORDER BY
    CASE minute_bucket
        WHEN '01-15' THEN 1
        WHEN '16-30' THEN 2
        WHEN '31-45' THEN 3
        WHEN '46-60' THEN 4
        WHEN '61-75' THEN 5
        WHEN '76-90' THEN 6
        WHEN '90+' THEN 7
        ELSE 8 END;    
    
-- 5. Matches where the team that was behind at halftime won. Compute the probability of winning when leading at halftime.
SELECT
    match_id,
    league_shortcut,
    season_start_year,
    home_team_id,
    away_team_id,
    home_goals_ht,
    away_goals_ht,
    home_goals_ft,
    away_goals_ft,
    CASE
        WHEN home_goals_ht < away_goals_ht
             AND home_goals_ft > away_goals_ft
        THEN 'Home Comeback'
        WHEN away_goals_ht < home_goals_ht
             AND away_goals_ft > home_goals_ft
        THEN 'Away Comeback'
    END AS comeback_type
FROM fact_match
WHERE is_finished = 1
  AND home_goals_ht IS NOT NULL
  AND away_goals_ht IS NOT NULL
  AND home_goals_ft IS NOT NULL
  AND away_goals_ft IS NOT NULL
  AND ((home_goals_ht < away_goals_ht
       AND home_goals_ft > away_goals_ft)
      OR
      (away_goals_ht < home_goals_ht
       AND away_goals_ft > home_goals_ft))
ORDER BY season_start_year, league_shortcut;

-- Compute the probability of winning when leading at halftime.
SELECT
    COUNT(*) AS matches_with_ht_leader,
    SUM(
        CASE
            WHEN home_goals_ht > away_goals_ht
                 AND home_goals_ft > away_goals_ft THEN 1
            WHEN away_goals_ht > home_goals_ht
                 AND away_goals_ft > home_goals_ft THEN 1
            ELSE 0
        END) AS ht_leader_wins,
    ROUND(100.0 * SUM(
            CASE
                WHEN home_goals_ht > away_goals_ht
                     AND home_goals_ft > away_goals_ft THEN 1
                WHEN away_goals_ht > home_goals_ht
                     AND away_goals_ft > home_goals_ft THEN 1
                ELSE 0
            END) / COUNT(*),2 ) AS win_probability_pct
FROM fact_match
WHERE is_finished = 1
  AND home_goals_ht IS NOT NULL
  AND away_goals_ht IS NOT NULL
  AND home_goals_ft IS NOT NULL
  AND away_goals_ft IS NOT NULL
  -- Exclude matches tied at halftime
  AND home_goals_ht <> away_goals_ht;

-- 6. Biggest comeback: a team trailing by 2 or more goals that won.
SELECT
    m.match_id,
    m.league_shortcut,
    m.season_start_year,
    h.team_name AS home_team,
    a.team_name AS away_team,
    CONCAT(
        m.home_goals_ht, '-',
        m.away_goals_ht
    ) AS halftime_score,
    CONCAT(
        m.home_goals_ft, '-',
        m.away_goals_ft) AS fulltime_score,
    CASE
        WHEN m.home_goals_ht <= m.away_goals_ht - 2
             AND m.home_goals_ft > m.away_goals_ft
        THEN h.team_name
        WHEN m.away_goals_ht <= m.home_goals_ht - 2
             AND m.away_goals_ft > m.home_goals_ft
        THEN a.team_name
    END AS comeback_winner,
    ABS(m.home_goals_ht - m.away_goals_ht) AS halftime_deficit

FROM fact_match m
JOIN dim_team h
    ON m.home_team_id = h.team_id
JOIN dim_team a
    ON m.away_team_id = a.team_id

WHERE m.is_finished = 1
  AND m.home_goals_ht IS NOT NULL
  AND m.away_goals_ht IS NOT NULL
  AND m.home_goals_ft IS NOT NULL
  AND m.away_goals_ft IS NOT NULL

  AND ((m.home_goals_ht <= m.away_goals_ht - 2
          AND m.home_goals_ft > m.away_goals_ft)
      OR
      (m.away_goals_ht <= m.home_goals_ht - 2
          AND m.away_goals_ft > m.home_goals_ft))

ORDER BY
    halftime_deficit DESC,
    m.season_start_year;

-- 7. Late drama: goals after minute 85 that changed the match result (use the score columns of fact_goal).
WITH late_goals AS (
    SELECT
        g.goal_id,
        g.match_id,
        g.minute,
        g.scorer_name,

        h.team_name AS home_team,
        a.team_name AS away_team,

        -- Score after the goal
        g.score_home_after,
        g.score_away_after,

        -- Determine the score before the goal
        CASE
            WHEN g.score_home_after > g.score_away_after
            THEN 'Home Leading'
            WHEN g.score_home_after < g.score_away_after
            THEN 'Away Leading'
            ELSE 'Draw' END AS result_after,

        LAG(g.score_home_after) OVER (
            PARTITION BY g.match_id
            ORDER BY g.minute, g.goal_id
        ) AS previous_home_score,

        LAG(g.score_away_after) OVER (
            PARTITION BY g.match_id
            ORDER BY g.minute, g.goal_id
        ) AS previous_away_score

    FROM fact_goal g
    JOIN fact_match m
        ON g.match_id = m.match_id
    JOIN dim_team h
        ON m.home_team_id = h.team_id
    JOIN dim_team a
        ON m.away_team_id = a.team_id),

result_changes AS (
    SELECT *,
        CASE
            WHEN previous_home_score > previous_away_score
            THEN 'Home Leading'
            WHEN previous_home_score < previous_away_score
            THEN 'Away Leading'
            ELSE 'Draw' END AS result_before
    FROM late_goals
    WHERE minute > 85
      AND previous_home_score IS NOT NULL
      AND previous_away_score IS NOT NULL)

SELECT
    goal_id,
    match_id,
    minute,
    scorer_name,
    home_team,
    away_team,

    CONCAT(
        previous_home_score, '-',
        previous_away_score
    ) AS score_before,
    CONCAT(
        score_home_after, '-',
        score_away_after
    ) AS score_after,
    result_before,
    result_after

FROM result_changes
WHERE result_before <> result_after
ORDER BY minute DESC, match_id;
    
-- 8. Top 10 scorers per season; share of penalties.
WITH scorer_stats AS (
    SELECT
        m.league_shortcut,
        m.season_start_year,
        g.scorer_id,
        MAX(g.scorer_name) AS scorer_name,

        -- Total goals excluding own goals
        COUNT(*) AS total_goals,

        -- Total penalty goals
        SUM(CASE
			WHEN g.is_penalty = 1 THEN 1
			ELSE 0 END) AS penalty_goals
    FROM fact_goal g
    JOIN fact_match m
        ON g.match_id = m.match_id
    WHERE g.is_own_goal = 0
      AND g.scorer_id IS NOT NULL
    GROUP BY 1,2,3),
ranked_scorers AS (
    SELECT *,
        ROUND(100.0 * penalty_goals / NULLIF(total_goals, 0),2) AS penalty_share_pct,
        ROW_NUMBER() OVER (
            PARTITION BY league_shortcut, season_start_year
            ORDER BY total_goals DESC, scorer_id) AS scorer_rank
    FROM scorer_stats)
SELECT
    league_shortcut,
    season_start_year,
    scorer_rank,
    scorer_name,
    total_goals,
    penalty_goals,
    penalty_share_pct
FROM ranked_scorers
WHERE scorer_rank <= 10
ORDER BY 1,2,3;

-- 9. Average attendance per stadium; correlation between attendance and home points.
SELECT
    v.venue_id,
    v.stadium,
    v.city,
    COUNT(m.match_id) AS total_matches,
    ROUND(AVG(m.attendance), 2) AS avg_attendance
FROM fact_match m
JOIN dim_venue v
    ON m.venue_id = v.venue_id
WHERE m.attendance IS NOT NULL
GROUP BY 1,2,3 ORDER BY 5 DESC;

-- home points.
SELECT
    match_id,
    home_team_id,
    attendance,
    CASE
        WHEN home_goals_ft > away_goals_ft THEN 3
        WHEN home_goals_ft = away_goals_ft THEN 1
        ELSE 0
    END AS home_points
FROM fact_match
WHERE is_finished = 1
  AND attendance IS NOT NULL
  AND home_goals_ft IS NOT NULL
  AND away_goals_ft IS NOT NULL;

-- Correlation Between Attendance and Home Points
WITH match_data AS (
    SELECT
        attendance AS x,
        CASE
            WHEN home_goals_ft > away_goals_ft THEN 3
            WHEN home_goals_ft = away_goals_ft THEN 1
            ELSE 0
        END AS y
    FROM fact_match
    WHERE is_finished = 1
      AND attendance IS NOT NULL
      AND home_goals_ft IS NOT NULL
      AND away_goals_ft IS NOT NULL),
stats AS (
    SELECT
        COUNT(*) AS n,
        SUM(x) AS sum_x,
        SUM(y) AS sum_y,
        SUM(x * y) AS sum_xy,
        SUM(x * x) AS sum_x2,
        SUM(y * y) AS sum_y2
    FROM match_data)
SELECT
    ROUND((n * sum_xy - sum_x * sum_y)
        /NULLIF(SQRT(
                (n * sum_x2 - sum_x * sum_x)
                *
                (n * sum_y2 - sum_y * sum_y)),0),4
    ) AS attendance_home_points_correlation
FROM stats;
-- 10. The matchday with the most goals in history
SELECT
    league_shortcut,
    season_start_year,
    matchday,
    COUNT(*) AS total_matches,
    SUM(home_goals_ft + away_goals_ft) AS total_goals
FROM fact_match
WHERE is_finished = 1
  AND home_goals_ft IS NOT NULL
  AND away_goals_ft IS NOT NULL
  AND matchday IS NOT NULL
GROUP BY 1,2,3 ORDER BY 4 DESC LIMIT 1;

-- 11.Find the Top 10 Highest-Scoring Matchdays
SELECT
    league_shortcut,
    season_start_year,
    matchday,
    COUNT(*) AS total_matches,
    SUM(home_goals_ft + away_goals_ft) AS total_goals
FROM fact_match
WHERE is_finished = 1
  AND home_goals_ft IS NOT NULL
  AND away_goals_ft IS NOT NULL
  AND matchday IS NOT NULL
GROUP BY 1,2,3 ORDER BY 4,5 DESC LIMIT 10;

-- 12.List every team-season where points differ
SELECT
    COUNT(*) AS total_matches,
    SUM(CASE
            WHEN recorded_goals <>
                 home_goals_ft + away_goals_ft
            THEN 1 ELSE 0 END) AS mismatched_matches,
    ROUND(100.0 * SUM(
            CASE
                WHEN recorded_goals <>
                     home_goals_ft + away_goals_ft
                THEN 1 ELSE 0 END
        ) / NULLIF(COUNT(*), 0),2
    ) AS mismatch_percentage

FROM goal_counts;    

SELECT *
FROM (
    SELECT
        m.match_id,
        m.league_shortcut,
        m.season_start_year,
        m.home_goals_ft + m.away_goals_ft AS expected_goals,
        COUNT(g.goal_id) AS recorded_goals
    FROM fact_match m
    LEFT JOIN fact_goal g
        ON m.match_id = g.match_id
    WHERE m.is_finished = 1
      AND m.home_goals_ft IS NOT NULL
      AND m.away_goals_ft IS NOT NULL
    GROUP BY
        m.match_id,
        m.league_shortcut,
        m.season_start_year,
        m.home_goals_ft,
        m.away_goals_ft) x
WHERE expected_goals <> recorded_goals;

-- 13. Longest unbeaten streak per team across seasons.
WITH team_matches AS (
    SELECT
        match_id,
        kickoff_utc,
        home_team_id AS team_id,
        CASE WHEN home_goals_ft >= away_goals_ft THEN 1 ELSE 0 END AS unbeaten
    FROM fact_match
    WHERE is_finished = 1
      AND home_goals_ft IS NOT NULL
      AND away_goals_ft IS NOT NULL

    UNION ALL
    SELECT
        match_id,
        kickoff_utc,
        away_team_id AS team_id,
        CASE WHEN away_goals_ft >= home_goals_ft THEN 1 ELSE 0 END AS unbeaten
    FROM fact_match
    WHERE is_finished = 1
      AND home_goals_ft IS NOT NULL
      AND away_goals_ft IS NOT NULL),

streak_groups AS (
    SELECT *,
        SUM(CASE WHEN unbeaten = 0 THEN 1 ELSE 0 END)
        OVER (
            PARTITION BY team_id
            ORDER BY kickoff_utc, match_id
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS streak_group
    FROM team_matches),
unbeaten_streaks AS (
    SELECT
        team_id,
        streak_group,
        COUNT(*) AS streak_length,
        MIN(kickoff_utc) AS streak_start,
        MAX(kickoff_utc) AS streak_end
    FROM streak_groups
    WHERE unbeaten = 1
    GROUP BY team_id, streak_group),
ranked AS (
    SELECT *,
        ROW_NUMBER() OVER (
            PARTITION BY team_id
            ORDER BY streak_length DESC, streak_start) AS rn
    FROM unbeaten_streaks)
SELECT
    t.team_name,
    r.streak_length,
    r.streak_start,
    r.streak_end
FROM ranked r
JOIN dim_team t ON r.team_id = t.team_id
WHERE rn = 1
ORDER BY streak_length DESC;

-- 14. Rolling Points Over the Last Five Matches
WITH team_matches AS (
    SELECT
        match_id,
        kickoff_utc,
        home_team_id AS team_id,
        CASE
            WHEN home_goals_ft > away_goals_ft THEN 3
            WHEN home_goals_ft = away_goals_ft THEN 1
            ELSE 0
        END AS points
    FROM fact_match
    WHERE is_finished = 1
      AND home_goals_ft IS NOT NULL
      AND away_goals_ft IS NOT NULL

    UNION ALL

    SELECT
        match_id,
        kickoff_utc,
        away_team_id AS team_id,
        CASE
            WHEN away_goals_ft > home_goals_ft THEN 3
            WHEN away_goals_ft = home_goals_ft THEN 1
            ELSE 0
        END AS points
    FROM fact_match
    WHERE is_finished = 1
      AND home_goals_ft IS NOT NULL
      AND away_goals_ft IS NOT NULL)

SELECT
    t.team_name,
    tm.match_id,
    tm.kickoff_utc,
    tm.points,

    SUM(tm.points) OVER (
        PARTITION BY tm.team_id
        ORDER BY tm.kickoff_utc, tm.match_id
        ROWS BETWEEN 4 PRECEDING AND CURRENT ROW
    ) AS rolling_5_match_points

FROM team_matches tm
JOIN dim_team t ON tm.team_id = t.team_id
ORDER BY t.team_name, tm.kickoff_utc;

-- 15. Promoted Teams' First BL1 Season Points vs Pre-Promotion Elo
WITH team_seasons AS (
    SELECT DISTINCT
        league_shortcut,
        season_start_year,
        home_team_id AS team_id
    FROM fact_match
    UNION
    SELECT DISTINCT
        league_shortcut,
        season_start_year,
        away_team_id AS team_id
    FROM fact_match),
promoted AS (
    SELECT
        curr.team_id,
        curr.season_start_year AS promotion_season
    FROM team_seasons curr
    JOIN team_seasons prev
      ON curr.team_id = prev.team_id
     AND prev.season_start_year = curr.season_start_year - 1
    WHERE curr.league_shortcut = 'bl1'
      AND prev.league_shortcut = 'bl2'),

team_points AS (
    SELECT
        league_shortcut,
        season_start_year,
        home_team_id AS team_id,
        CASE
            WHEN home_goals_ft > away_goals_ft THEN 3
            WHEN home_goals_ft = away_goals_ft THEN 1
            ELSE 0
        END AS points
    FROM fact_match
    WHERE is_finished = 1
      AND home_goals_ft IS NOT NULL
      AND away_goals_ft IS NOT NULL

    UNION ALL

    SELECT
        league_shortcut,
        season_start_year,
        away_team_id AS team_id,
        CASE
            WHEN away_goals_ft > home_goals_ft THEN 3
            WHEN away_goals_ft = home_goals_ft THEN 1
            ELSE 0
        END AS points
    FROM fact_match
    WHERE is_finished = 1
      AND home_goals_ft IS NOT NULL
      AND away_goals_ft IS NOT NULL),

season_points AS (
    SELECT
        team_id,
        season_start_year,
        SUM(points) AS total_points
    FROM team_points
    WHERE league_shortcut = 'bl1'
    GROUP BY team_id, season_start_year),

elo_before_promotion AS (
    SELECT
        p.team_id,
        p.promotion_season,
        e.rating_after,
        ROW_NUMBER() OVER (
            PARTITION BY p.team_id, p.promotion_season
            ORDER BY m.kickoff_utc DESC, m.match_id DESC) AS rn
    FROM promoted p
    JOIN fact_match first_match
      ON first_match.league_shortcut = 'bl1'
     AND first_match.season_start_year = p.promotion_season
     AND (
         first_match.home_team_id = p.team_id
         OR first_match.away_team_id = p.team_id)
    JOIN elo_rating e ON e.team_id = p.team_id
    JOIN fact_match m ON m.match_id = e.match_id
    WHERE m.kickoff_utc < (
        SELECT MIN(f.kickoff_utc)
        FROM fact_match f
        WHERE f.league_shortcut = 'bl1'
          AND f.season_start_year = p.promotion_season))

SELECT DISTINCT
    t.team_name,
    p.promotion_season,
    sp.total_points AS first_bl1_season_points,
    e.rating_after AS pre_promotion_elo
FROM promoted p
JOIN dim_team t ON t.team_id = p.team_id
JOIN season_points sp
  ON sp.team_id = p.team_id
 AND sp.season_start_year = p.promotion_season
LEFT JOIN elo_before_promotion e
  ON e.team_id = p.team_id
 AND e.promotion_season = p.promotion_season
 AND e.rn = 1
ORDER BY p.promotion_season, sp.total_points DESC;

-- 16. Top 10 Highest Elo Ratings Ever Reached, With Date
SELECT
    t.team_name,
    e.rating_after AS elo_rating,
    m.kickoff_utc AS rating_date,
    e.match_id
FROM elo_rating e

JOIN dim_team t ON e.team_id = t.team_id
JOIN fact_match m ON e.match_id = m.match_id
ORDER BY
    e.rating_after DESC,
    m.kickoff_utc ASC
LIMIT 10;

-- 17. Percentage of Matches Where the Elo Favourite Won in Test Seasons
WITH favourites AS (
    SELECT
        m.match_id,
        m.league_shortcut,
        m.season_start_year,
        m.home_goals_ft,
        m.away_goals_ft,
        h.rating_before AS home_elo,
        a.rating_before AS away_elo,
        CASE
            WHEN h.rating_before > a.rating_before THEN 'HOME'
            WHEN a.rating_before > h.rating_before THEN 'AWAY'
            ELSE 'TIE' END AS favourite
    FROM fact_match m

    JOIN elo_rating h
      ON m.match_id = h.match_id
     AND m.home_team_id = h.team_id
    JOIN elo_rating a
      ON m.match_id = a.match_id
     AND m.away_team_id = a.team_id

    WHERE m.is_finished = 1
      AND m.home_goals_ft IS NOT NULL
      AND m.away_goals_ft IS NOT NULL)

SELECT
    league_shortcut,
    season_start_year,
    COUNT(*) AS matches_with_favourite,
    SUM(
        CASE
            WHEN favourite = 'HOME'
                 AND home_goals_ft > away_goals_ft THEN 1
            WHEN favourite = 'AWAY'
                 AND away_goals_ft > home_goals_ft THEN 1
            ELSE 0 END) AS favourite_wins,

    ROUND(100.0 * AVG(
            CASE
                WHEN favourite = 'HOME'
                     AND home_goals_ft > away_goals_ft THEN 1.0
                WHEN favourite = 'AWAY'
                     AND away_goals_ft > home_goals_ft THEN 1.0
                ELSE 0.0 END),2) AS favourite_win_pct
FROM favourites
WHERE favourite <> 'TIE'
  AND season_start_year IN (2024, 2025)
GROUP BY league_shortcut, season_start_year
ORDER BY season_start_year, league_shortcut;

-- 18. Compare Query 14 Performance Before and After Indexing
CREATE OR REPLACE VIEW fact_team_match AS
SELECT
    m.match_id,
    m.league_shortcut,
    m.season_start_year,
    m.matchday,
    m.kickoff_utc,
    m.home_team_id AS team_id,
    m.away_team_id AS opponent_id,
    'Home' AS venue,
    m.home_goals_ft AS goals_for,
    m.away_goals_ft AS goals_against,
    CASE
        WHEN m.home_goals_ft > m.away_goals_ft THEN 3
        WHEN m.home_goals_ft = m.away_goals_ft THEN 1
        ELSE 0
    END AS points,
    CASE
        WHEN m.home_goals_ft > m.away_goals_ft THEN 'W'
        WHEN m.home_goals_ft = m.away_goals_ft THEN 'D'
        ELSE 'L'
    END AS result
FROM fact_match m
WHERE m.is_finished = 1

UNION ALL

SELECT
    m.match_id,
    m.league_shortcut,
    m.season_start_year,
    m.matchday,
    m.kickoff_utc,
    m.away_team_id AS team_id,
    m.home_team_id AS opponent_id,
    'Away' AS venue,
    m.away_goals_ft AS goals_for,
    m.home_goals_ft AS goals_against,
    CASE
        WHEN m.away_goals_ft > m.home_goals_ft THEN 3
        WHEN m.away_goals_ft = m.home_goals_ft THEN 1
        ELSE 0
    END AS points,
    CASE
        WHEN m.away_goals_ft > m.home_goals_ft THEN 'W'
        WHEN m.away_goals_ft = m.home_goals_ft THEN 'D'
        ELSE 'L'
    END AS result
FROM fact_match m
WHERE m.is_finished = 1;

-- A. Check total rows
SELECT COUNT(*) AS total_team_match_rows
FROM fact_team_match;

SELECT venue, COUNT(*) AS total_rows
FROM fact_team_match
GROUP BY venue;
