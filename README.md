# Bundesliga Match Intelligence

An end-to-end football analytics project that transforms Bundesliga
match data into a structured MySQL database, performs advanced SQL
analytics, develops statistical prediction models, simulates league
seasons, evaluates predictive performance, and delivers interactive
insights through a Streamlit dashboard.

The project covers Germany's two professional football divisions:
Bundesliga 1 and Bundesliga 2, using historical match data from 2010 to
2025.

------------------------------------------------------------------------

## Project Overview

**Bundesliga Match Intelligence** combines data engineering, database
management, statistical modelling, sports analytics, and dashboard
development into one complete workflow.

The project follows this pipeline:

1.  Collect historical football match data from OpenLigaDB.
2.  Store raw match data as JSON files.
3.  Extract, transform, and load the data into MySQL using Python.
4.  Design relational database tables and perform SQL-based analysis.
5.  Validate database records against official league standings.
6.  Calculate historical team strength using Elo ratings.
7.  Build Poisson and Dixon--Coles goal-scoring models.
8.  Generate match predictions and simulate league seasons.
9.  Evaluate prediction accuracy and probability calibration.
10. Deploy an interactive Streamlit dashboard connected to Railway
    MySQL.

**Data source:** [OpenLigaDB](https://www.openligadb.de/)

-   Bundesliga 1: [`bl1`](https://api.openligadb.de/getmatchdata/bl1/2024)
-   Bundesliga 2: [`bl2`](https://api.openligadb.de/getmatchdata/bl2/2024)
-   Seasons: 2010--2025
-   Total league-season combinations: 32

## Key Features

### 1. Data Engineering and ETL

-   Extracts historical Bundesliga match data from OpenLigaDB JSON
    files.
-   Processes match, team, venue, and goal-level records using Python.
-   Loads structured data into MySQL dimension and fact tables.
-   Maintains ETL execution logs and record counts.
-   Supports reproducible database loading and model workflows.

### 2. SQL Database Design and Analytics

-   Designs a relational MySQL database using dimension and fact tables.
-   Uses primary keys, foreign keys, constraints, and database views.
-   Creates analytical queries for league standings and team
    performance.
-   Analyses home advantage, goal patterns, comeback wins, and
    attendance.
-   Calculates player scoring statistics and penalty contributions.
-   Identifies team unbeaten streaks and rolling five-match performance.
-   Analyses historical Elo ratings and promoted-team performance.

### 3. Data Quality and Validation

-   Checks duplicate match and goal identifiers.
-   Identifies missing kickoff dates and invalid records.
-   Validates team references and goal information.
-   Compares calculated league points with official standings.
-   Stores data-quality results in `dq_results`.
-   Maintains ETL execution information in `etl_run_log`.

### 4. Elo Rating Model

-   Initializes team ratings at 1500.
-   Fits Elo parameters using the 2010--2018 training period.
-   Rebuilds historical pre-match and post-match ratings.
-   Incorporates home advantage and goal-difference adjustments.
-   Handles matches with identical kickoff timestamps simultaneously.

### 5. Poisson Goal Prediction

-   Trains separate Poisson regression models for home and away goals.
-   Uses pre-match Elo differences as model input.
-   Estimates expected home and away goals.
-   Converts expected goals into scoreline probabilities.
-   Aggregates scoreline probabilities into Home, Draw, and Away
    outcomes.

### 6. Dixon--Coles Model

-   Applies a low-score correction to the Poisson model.
-   Adjusts probabilities for 0--0, 0--1, 1--0, and 1--1 scorelines.
-   Produces corrected scoreline and match-outcome probabilities.
-   Compares the corrected model with the baseline Poisson model.

### 7. Monte Carlo Season Simulation

-   Runs 10,000 simulations for a selected league-season snapshot.
-   Simulates remaining fixtures using Poisson goal estimates.
-   Estimates final league positions and expected points.
-   Calculates title, top-four, and bottom-three probabilities.
-   Stores simulation snapshots in MySQL.

### 8. Model Evaluation and Calibration

-   Evaluates predictions on held-out matches from 2019--2025.
-   Calculates classification accuracy, multiclass Brier score, and log
    loss.
-   Uses reliability analysis to assess probability calibration.
-   Calculates Expected Calibration Error (ECE) separately for Home,
    Draw, and Away outcomes.
-   Stores match-level predictions and aggregated evaluation results in
    MySQL.

### 9. Interactive Streamlit Dashboard

-   Displays historical league statistics and standings.
-   Explores team performance and Elo rating history.
-   Provides match predictions and scoreline information.
-   Displays stored Monte Carlo simulation probabilities.
-   Compares model performance and calibration.
-   Monitors database health, ETL logs, and validation results.

------------------------------------------------------------------------

## Data Coverage

The source dataset contains the following records:

  Dataset measure                     Count
  ---------------------------- ------------
  League-season combinations             32
  Matches                             9,792
  Goals                              27,983
  Unique teams                           55
  Unique venues                         274
  Seasons                        2010--2025

These figures represent the overall source-data coverage. The connected
MySQL database and dashboard display the records and analytical outputs
currently loaded.

------------------------------------------------------------------------

## Technology Stack

  Area                      Technologies
  ------------------------- ---------------------------
  Programming               Python
  Database                  MySQL
  Cloud database hosting    Railway
  Data processing           Pandas, NumPy
  Database connectivity     SQLAlchemy, PyMySQL
  Statistical modelling     SciPy, scikit-learn
  Visualisation             Plotly, Matplotlib
  Dashboard                 Streamlit
  Development environment   Jupyter Notebook
  Data source               OpenLigaDB JSON/API
  Deployment                Streamlit Community Cloud

------------------------------------------------------------------------

## End-to-End Project Workflow

``` text
                 OpenLigaDB
                     |
                     v
          Historical JSON Files
          BL1 + BL2 (2010–2025)
                     |
                     v
              Python ETL
         Extract -> Transform -> Load
                     |
                     v
              MySQL Database
               bundesliga_db
                     |
          +----------+----------+
          |                     |
          v                     v
    SQL Analytics         Data Validation
    and Reporting         and DQ Checks
          |                     |
          +----------+----------+
                     |
                     v
              Elo Rating Model
              Training: 2010–2018
                     |
                     v
          Poisson Goal Prediction
                     |
                     v
          Dixon–Coles Correction
                     |
                     v
          Match Outcome Predictions
          Held-out Test: 2019–2025
                     |
          +----------+----------+
          |                     |
          v                     v
    Model Evaluation       Calibration
    Accuracy, Brier        Reliability, ECE
    Score, Log Loss
          |                     |
          +----------+----------+
                     |
                     v
          Monte Carlo Simulation
              10,000 Runs
                     |
                     v
          Analytical Results in MySQL
                     |
                     v
           Railway MySQL Database
                     |
                     v
        Streamlit Community Cloud
                     |
                     v
        Bundesliga Match Intelligence
             Dashboard
```

------------------------------------------------------------------------

## Database Design

The project uses a MySQL database named `bundesliga_db`.

### Database tables and views

  -----------------------------------------------------------------------
  Table / View                        Purpose
  ----------------------------------- -----------------------------------
  `dim_league`                        Bundesliga league reference data

  `dim_team`                          Team information and metadata

  `dim_venue`                         Stadium and venue information

  `fact_match`                        Match-level facts, scores, dates,
                                      teams, and attendance

  `fact_goal`                         Goal-level event information

  `fact_team_match`                   View presenting matches from each
                                      participating team's perspective

  `elo_rating`                        Historical pre-match and post-match
                                      Elo ratings

  `table_validation`                  Official standings used for points
                                      validation

  `dq_results`                        Stored data-quality check results

  `sim_results`                       Monte Carlo simulation snapshots

  `etl_run_log`                       ETL execution and row-count
                                      information

  `prediction_evaluation`             Match-level predictions and actual
                                      outcomes

  `model_evaluation_summary`          Aggregated model evaluation metrics

  `model_calibration_summary`         Home, Draw, and Away calibration
                                      results
  -----------------------------------------------------------------------

**Note:** `fact_team_match` is a database view, not a separate physical
table.

------------------------------------------------------------------------

## Modelling Approach

### 1. Elo Rating Model

The Elo model estimates team strength based on historical match results.

The model starts each team at a rating of 1500 and fits its parameters
using matches from 2010--2018.

  Parameter                            Fitted value
  ---------------------------------- --------------
  K-factor                                   22.183
  Home advantage                             55.735
  Goal-difference multiplier scale            0.556

The goal-difference multiplier adjusts rating changes according to the
margin of victory.

Matches sharing the same kickoff timestamp are updated simultaneously to
prevent one match from influencing another match in the same kickoff
group.

### 2. Poisson Expected-Goals Models

Separate Poisson regression models estimate home and away goals using
the pre-match Elo difference.

  Model          Intercept   Elo-difference coefficient
  ------------ ----------- ----------------------------
  Home goals     0.4442368                   +0.4224828
  Away goals     0.2031648                   -0.3257579

The models are trained on 5,508 matches from 2010--2018.

The predicted goal rates are converted into scoreline probabilities and
aggregated into Home, Draw, and Away probabilities.

### 3. Dixon--Coles Correction

The Dixon--Coles model extends the independent Poisson goal model by
adjusting the probabilities of low-scoring outcomes.

The four corrected scorelines are:

-   0--0
-   0--1
-   1--0
-   1--1

Fitted low-score parameter:

``` ini
rho = -0.0904450093
```

The corrected score matrix is aggregated using the correct outcome
orientation:

-   Home win: home goals greater than away goals.
-   Draw: home goals equal away goals.
-   Away win: away goals greater than home goals.

### 4. Monte Carlo Season Simulation

The simulation estimates final league standings by repeatedly sampling
future home and away goals from Poisson distributions.

Each simulation calculates the final points and league positions of all
teams.

The stored outputs include:

-   Expected points
-   Title probability
-   Top-four probability
-   Bottom-three probability

**Example simulation snapshot:** Bundesliga 2, 2025, after matchday 17.

The example uses 153 completed matches and 153 remaining fixtures. It
uses information available at the selected cutoff and frozen Elo ratings
for the remaining fixtures. Actual future match scores are not used as
simulation inputs.

------------------------------------------------------------------------

## Model Evaluation

The final held-out evaluation uses 4,284 completed matches from
2019--2025.

  Model                           Matches   Accuracy   Multiclass Brier Score   Log Loss
  ----------------------------- --------- ---------- ------------------------ ----------
  Poisson Elo Goal Model            4,284    0.46639                 0.627050   1.042777
  Dixon--Coles Elo Goal Model       4,284    0.46639                 0.627206   1.042602

### Interpretation

Both models achieved the same classification accuracy.

-   The Poisson model achieved a slightly lower Brier score.
-   The Dixon--Coles model achieved a slightly lower log loss.
-   The differences are small and do not establish a clear overall
    winner.

### Expected Calibration Error (ECE)

ECE measures the difference between predicted probabilities and observed
outcome frequencies across probability bins.

The project calculates ECE separately for Home, Draw, and Away using ten
bins.

  Model                           Home ECE   Draw ECE   Away ECE
  ----------------------------- ---------- ---------- ----------
  Poisson Elo Goal Model          0.059242   0.007670   0.053709
  Dixon--Coles Elo Goal Model     0.049141   0.013802   0.045643

Lower ECE indicates better calibration under the selected binning
method. ECE should be interpreted alongside Brier score and log loss
because its value depends on the number and boundaries of the bins.

------------------------------------------------------------------------

## Streamlit Dashboard

[LIVE APP](https://7md2usmeczsjb7vbc3n3pj.streamlit.app/)
  -----------------------------------------------------------------------
  Page                                Functionality
  ----------------------------------- -----------------------------------
  Overview                            Season-level match, goal, and
                                      league statistics

  Time Machine Table                  Historical league standings by
                                      league, season, and matchday

  Team Profile                        Team performance, Elo history,
                                      home/away points, and recent form

  Match Predictor                     Home/Draw/Away probabilities and
                                      scoreline information

  Title Race                          Stored Monte Carlo title, top-four,
                                      and bottom-three probabilities

  Home Advantage Lab                  Home and away performance analysis,
                                      including the 2020/21 season

  Model Report Card                   Held-out model metrics and
                                      probability calibration

  Data Health                         Database objects, ETL logs,
                                      data-quality checks, and standings
                                      validation
  -----------------------------------------------------------------------

The dashboard reads its analytical outputs from MySQL. Missing
simulation or evaluation results are not fabricated automatically.

------------------------------------------------------------------------

## Repository Structure

Recommended GitHub repository structure:

``` text
bundesliga-match-intelligence/
│
├── data/
│   └── raw/
│       └── OpenLigaDB JSON files
│
├── notebooks/
│   └── Bundesliga_Match_Intelligence_Cleaned.ipynb
│
├── sql/
│   └── database_setup_and_analytics.sql
│
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

The SQL folder contains database creation, table definitions, and
analytical queries. The notebook contains the Python ETL, modelling,
simulation, and evaluation workflow.

Keep actual `.env` files, database passwords, and private credentials
out of GitHub.

Raw JSON files can also be excluded if they make the repository too
large. Include instructions for obtaining the source data instead.

------------------------------------------------------------------------

## Installation and Local Setup

### 1. Clone the repository

``` bash
git clone https://github.com/<your-github-username>/bundesliga-match-intelligence.git

cd bundesliga-match-intelligence
```

### 2. Create a virtual environment

Windows PowerShell:

``` powershell
python -m venv .venv

.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

``` bash
python -m pip install -r requirements.txt
```

Core packages:

``` text
streamlit
pandas
numpy
sqlalchemy
pymysql
cryptography
python-dotenv
scipy
scikit-learn
plotly
matplotlib
```

### 4. Create the MySQL database

Create the database:

``` sql
CREATE DATABASE bundesliga_db;

USE bundesliga_db;
```

Run the SQL setup script to create the required dimension, fact, and
analytical tables.

Create the `fact_team_match` view after its underlying tables are
available.

### 5. Configure the local database connection

Create a `.env` file in the project root:

``` ini
DATABASE_URL=mysql+pymysql://YOUR_USER:USER_URL_ENCODED_PASSWORD@localhost:3306/bundesliga_db
```

Replace the placeholders with your own database credentials.

URL-encode special characters in the password. Do not upload the `.env`
file to GitHub.

### 6. Add the source JSON files

Place the 32 OpenLigaDB season JSON files in the raw-data folder
expected by the notebook, or update the notebook input paths to match
your local directory.

### 7. Execute the notebook

Open:

``` text
notebooks/Bundesliga_Match_Intelligence_Cleaned.ipynb
```

Run the notebook sections in the correct order:

1.  Database connection and configuration.
2.  Data extraction and transformation.
3.  Data loading into MySQL.
4.  Data-quality checks and standings validation.
5.  Elo rating calculation and storage.
6.  Poisson goal-model training.
7.  Dixon--Coles correction.
8.  Historical match predictions.
9.  Model evaluation and calibration.
10. Monte Carlo simulation and storage.

**Important:** Some notebook cells rebuild or overwrite database tables.
Back up your database before rerunning write operations. Do not execute
individual cells out of order unless their required variables and
database objects already exist.

### 8. Launch Streamlit locally

``` bash
streamlit run app.py
```

Open the local URL displayed in the terminal.

------------------------------------------------------------------------

## Cloud Deployment

The project uses **Railway for MySQL hosting** and **Streamlit Community
Cloud for dashboard deployment**.

### 1. Railway MySQL

-   Create a Railway project.
-   Add a MySQL database service.
-   Migrate the existing `bundesliga_db` database to Railway.
-   Confirm that the required tables and views exist.
-   Use the Railway-provided database connection details.

### 2. Streamlit Community Cloud

-   Push the project repository to GitHub.
-   Open [Streamlit Community Cloud](https://share.streamlit.io/).
-   Create a new app using the GitHub repository.
-   Select the correct branch and `app.py` entry point.
-   Configure the database connection in the app's Secrets settings.

Example Streamlit Secrets configuration:

``` toml
DATABASE_URL = "mysql+pymysql://YOUR_USER:YOUR_PASSWORD@YOUR_RAILWAY_HOST:YOUR_PORT/bundesliga_db"
```

Use the connection details supplied by Railway. Do not use `localhost`
for the Railway database connection in the deployed application.

The application should read `DATABASE_URL` from the environment or
Streamlit Secrets, depending on the execution environment.

**Security:** Never commit Railway credentials, database passwords, or
private connection strings to GitHub.

------------------------------------------------------------------------

## Data and Modelling Notes

-   Training period: 2010--2018.
-   Held-out test period: 2019--2025.
-   Match-outcome evaluation uses completed matches with known final
    scores.
-   Historical expected goals are calculated from pre-match Elo ratings.
-   Future simulation fixtures use information available at the selected
    snapshot cutoff.
-   Relegation probability represents finishing in the bottom three.
-   Calibration results use ten probability bins.
-   The dashboard's fixed-draw Elo estimate is a heuristic, not the
    trained Poisson/Dixon--Coles model.
-   Monte Carlo probabilities are model-based estimates, not guarantees.
-   Dashboard results depend on the records and analytical outputs
    stored in the connected MySQL database.

------------------------------------------------------------------------

## Future Improvements

-   Automate incremental ETL scheduling and monitoring.
-   Add automated tests for ETL transformations and model calculations.
-   Improve out-of-time validation and model comparison.
-   Integrate additional statistical features into match predictions.
-   Add automated data-drift and model-performance monitoring.
-   Improve dashboard performance through SQL query optimization.
-   Add more detailed player-level and team-level analytics.
-   Extend simulation analysis to additional league seasons.

------------------------------------------------------------------------

## Acknowledgements

-   [OpenLigaDB](https://www.openligadb.de/) for historical football
    match data.
-   [Python](https://www.python.org/)
-   [MySQL](https://www.mysql.com/)
-   [Railway](https://railway.com/)
-   [Streamlit](https://streamlit.io/)
-   [Pandas](https://pandas.pydata.org/)
-   [scikit-learn](https://scikit-learn.org/)
-   [Plotly](https://plotly.com/)

------------------------------------------------------------------------

**Bundesliga Match Intelligence**

*An end-to-end football analytics platform built with Python, SQL,
statistical modelling, and Streamlit.*
