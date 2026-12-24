# Bundesliga Match Intelligence

An end-to-end football analytics project that transforms Bundesliga
match data into a structured MySQL database, builds team-strength and
goal-scoring models, simulates league seasons, evaluates match
predictions, and presents insights through a Streamlit dashboard.

## Project Overview

**Bundesliga Match Intelligence** analyses Germany's top two
professional football divisions:

-   Bundesliga 1 (`bl1`)
-   Bundesliga 2 (`bl2`)
-   Seasons: 2010--2025
-   Data source: [OpenLigaDB](https://www.openligadb.de/)

The project combines data engineering, SQL analytics, statistical
modelling, model evaluation, and interactive visualisation in one
workflow.

## Key Features

-   **Automated ETL:** Extracts raw OpenLigaDB JSON files, transforms
    the records, and loads dimension and fact tables into MySQL.
-   **Data quality checks:** Checks duplicate identifiers, missing
    kickoff dates, invalid team references, and invalid goal values.
-   **Standings validation:** Compares points calculated from match
    results with official points stored for validation.
-   **Elo ratings:** Fits Elo parameters on the 2010--2018 training
    period and rebuilds historical pre-match and post-match ratings.
-   **Expected-goals modelling:** Trains separate Poisson regression
    models for home and away goals.
-   **Dixon--Coles modelling:** Applies a low-score correction to
    improve the scoreline probability model.
-   **Monte Carlo simulation:** Runs 10,000 simulations for a selected
    league-season snapshot and estimates title, top-four, and
    bottom-three probabilities.
-   **Held-out evaluation:** Evaluates match outcome probabilities on
    2019--2025 matches.
-   **Calibration analysis:** Uses reliability diagrams and Expected
    Calibration Error (ECE) to assess probability calibration.
-   **Interactive dashboard:** Explores league tables, team performance,
    match predictions, season simulations, model metrics, and data
    health.

## Data Coverage

The source dataset used in this project contains:

  Dataset measure                     Count
  ---------------------------- ------------
  League-season combinations             32
  Matches                             9,792
  Goals                              27,983
  Unique teams                           55
  Unique venues                         274
  Seasons                        2010--2025

These are source-data coverage figures. The dashboard displays records
available in the connected MySQL database and may show a smaller subset
if only some league-seasons or derived outputs have been loaded.

## Technology Stack

  Area                    Tools
  ----------------------- ---------------------
  Programming             Python
  Database                MySQL
  Data processing         Pandas, NumPy
  Database connectivity   SQLAlchemy, PyMySQL
  Statistical modelling   SciPy, scikit-learn
  Visualisation           Plotly, Matplotlib
  Dashboard               Streamlit
  Data source             OpenLigaDB JSON/API

## Project Workflow

``` text
OpenLigaDB JSON files
        |
        v
Python ETL: extract, transform, load
        |
        v
MySQL dimensions and fact tables
        |
        +------> Data quality checks
        |
        +------> Official standings validation
        |
        v
Elo ratings (training: 2010–2018)
        |
        v
Poisson home-goal and away-goal models
        |
        +------> Dixon–Coles low-score correction
        |
        v
Held-out match predictions (test: 2019–2025)
        |
        +------> Accuracy, Brier score, log loss
        |
        +------> Reliability curves and ECE
        |
        v
Monte Carlo season simulation
        |
        v
MySQL analytical outputs and Streamlit dashboard
```

## Database Design

The project uses a MySQL database named `bundesliga_db`.

  -----------------------------------------------------------------------
  Table / view                        Purpose
  ----------------------------------- -----------------------------------
  `dim_league`                        League reference data

  `dim_team`                          Team reference data and team
                                      metadata

  `dim_venue`                         Stadium and venue reference data

  `fact_match`                        Match-level facts, scores, dates,
                                      teams, and attendance

  `fact_goal`                         Goal-level event data

  `fact_team_match`                   View presenting each match from
                                      each participating team's
                                      perspective

  `elo_rating`                        Team Elo ratings before and after
                                      each match

  `table_validation`                  Official standings data used for
                                      points validation

  `dq_results`                        Stored data-quality check results

  `sim_results`                       Monte Carlo season simulation
                                      snapshots

  `etl_run_log`                       ETL execution and row-count log

  `prediction_evaluation`             Match-level predicted probabilities
                                      and actual outcomes

  `model_evaluation_summary`          Aggregated held-out model metrics

  `model_calibration_summary`         Per-outcome calibration error
                                      summaries
  -----------------------------------------------------------------------

The `fact_team_match` object is a database view in the current schema,
not a separate physical fact table.

## Modelling Approach

### 1. Elo rating model

The Elo model starts each team at a rating of 1500. Its parameters are
fitted using matches from 2010--2018:

  Parameter                            Fitted value
  ---------------------------------- --------------
  K-factor                                   22.183
  Home advantage                             55.735
  Goal-difference multiplier scale            0.556

The goal-difference multiplier adjusts the size of rating changes when a
match is won by more than one goal. Matches with the same kickoff
timestamp are updated simultaneously so that one match in a shared
kickoff group does not influence another match in that same group.

### 2. Poisson expected-goals models

Separate Poisson regression models estimate home and away goals using
the pre-match Elo difference.

  Model          Intercept   Elo-difference coefficient
  ------------ ----------- ----------------------------
  Home goals     0.4442368                   +0.4224828
  Away goals     0.2031648                   -0.3257579

The models are fitted on all 5,508 training-period matches from
2010--2018. The expected-goal estimates are then converted into
scoreline probabilities and aggregated into Home, Draw, and Away
probabilities.

### 3. Dixon--Coles correction

The Dixon--Coles model adjusts the probabilities of the four low-scoring
outcomes: 0--0, 0--1, 1--0, and 1--1.

The fitted low-score parameter is:

`rho = -0.0904450093`

The final outcome probabilities use the correct score-matrix
orientation: home wins when home goals exceed away goals, draws lie on
the diagonal, and away wins occur when away goals exceed home goals.

### 4. Monte Carlo season simulation

The simulation samples future home and away goals from Poisson
distributions and calculates each team's final league position across
10,000 runs.

It reports:

-   Expected points
-   Title probability
-   Top-four probability
-   Bottom-three probability

The example stored snapshot is **Bundesliga 2, 2025, after matchday
17**. The simulation uses results available at the selected cutoff and
frozen Elo ratings for the remaining fixtures. It does not use actual
future match scores as simulation inputs.

## Model Evaluation

The final held-out evaluation uses 4,284 completed matches from
2019--2025.

  Model                           Matches   Accuracy   Multiclass Brier score   Log loss
  ----------------------------- --------- ---------- ------------------------ ----------
  Poisson Elo Goal Model            4,284    0.46639                 0.627050   1.042777
  Dixon--Coles Elo Goal Model       4,284    0.46639                 0.627206   1.042602

**Interpretation:** Both models have the same classification accuracy.
The Poisson model has a slightly lower Brier score, while the
Dixon--Coles model has a slightly lower log loss. These differences are
small and do not establish a clear overall winner.

### Expected Calibration Error

ECE is calculated separately for Home, Draw, and Away probabilities
using ten probability bins.

  Model                           Home ECE   Draw ECE   Away ECE
  ----------------------------- ---------- ---------- ----------
  Poisson Elo Goal Model          0.059242   0.007670   0.053709
  Dixon--Coles Elo Goal Model     0.049141   0.013802   0.045643

Lower ECE indicates closer agreement between predicted probabilities and
observed frequencies for the selected binning method. ECE depends on the
number and boundaries of bins, so it should be interpreted alongside
other evaluation metrics.

## Streamlit Dashboard

The dashboard provides the following pages:

1.  **Overview** --- season-level match and goal statistics.
2.  **Time Machine Table** --- historical league standings by league,
    season, and matchday.
3.  **Team Profile** --- team performance and Elo history.
4.  **Match Predictor** --- estimated Home/Draw/Away probabilities and
    scoreline information.
5.  **Title Race** --- stored Monte Carlo title, top-four, and
    relegation probabilities.
6.  **Home Advantage Lab** --- analysis of home and away performance.
7.  **Model Report Card** --- model evaluation and calibration
    information.
8.  **Data Health** --- database objects, ETL logs, data-quality checks,
    and standings validation.

The dashboard reads from MySQL. It does not generate missing simulation
or evaluation results automatically.

## Repository Structure

A suggested GitHub repository layout:

``` text
bundesliga-match-intelligence/
|
├── data/
│   └── raw/
│       └── OpenLigaDB JSON files
|
├── notebooks/
│   └── Bundesliga_Match_Intelligence_Cleaned.ipynb
|
├── app.py
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

Keep the actual `.env` file and database credentials out of GitHub. The
raw JSON files may also be excluded if they make the repository too
large; document how to obtain them instead.

## Installation and Setup

### 1. Clone the repository

``` bash
git clone https://github.com/<your-github-username>/bundesliga-match-intelligence.git
cd bundesliga-match-intelligence
```

### 2. Create and activate a virtual environment

Windows PowerShell:

``` powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

Create a `requirements.txt` with the packages used by the notebook and
dashboard, then run:

``` bash
python -m pip install -r requirements.txt
```

Core packages include:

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

Create the database in MySQL:

``` sql
CREATE DATABASE bundesliga_db;
```

Run the schema setup for the dimension, fact, and analytical tables
before executing the ETL and modelling workflow. The notebook expects
the project tables and views described above.

### 5. Configure the database connection

Create a local `.env` file in the project root:

``` env
DATABASE_URL=mysql+pymysql://YOUR_USER:YOUR_URL_ENCODED_PASSWORD@localhost:3306/bundesliga_db
```

Replace the placeholders with your own MySQL credentials. URL-encode
special characters in the password. Do not commit `.env` to GitHub.

### 6. Add the source JSON files

Place the 32 OpenLigaDB season JSON files in the raw-data folder
expected by the notebook, or update the notebook's input path to match
your local folder.

### 7. Run the notebook

Open `notebooks/Bundesliga_Match_Intelligence_Cleaned.ipynb` in Jupyter
Notebook or JupyterLab and execute the sections in order.

**Important:** The Elo save cell rebuilds the `elo_rating` table, and
other ETL/model cells write to MySQL. Back up your database before
rerunning write operations. Do not run the notebook from the middle
unless the required earlier variables and database tables already exist.

### 8. Launch the dashboard

From the repository root, run:

``` bash
streamlit run app.py
```

Streamlit will display a local URL in the terminal. Open that URL in
your browser.

## Data and Modelling Notes

-   Training period: 2010--2018.
-   Held-out test period: 2019--2025.
-   The final match-outcome evaluation uses completed matches with known
    final scores.
-   Historical expected goals are calculated from each match's pre-match
    Elo ratings. For season simulation, future fixtures use ratings
    available at the selected snapshot cutoff.
-   Relegation probability in the simulation represents finishing in the
    bottom three.
-   Calibration results use ten bins and should be interpreted with that
    binning choice in mind.
-   The fixed-draw Elo estimate in the dashboard is a heuristic, not the
    trained Poisson/Dixon--Coles model. Treat it as an indicative
    estimate rather than a calibrated probability.
-   Simulation probabilities are estimates based on the model
    assumptions and the remaining fixture list; they are not guarantees.

## Future Improvements

-   Automate incremental ETL scheduling and monitoring.
-   Add automated tests for ETL transformations, model calculations, and
    probability constraints.
-   Add more robust model comparison and out-of-time validation.
-   Improve dashboard integration with stored evaluation summaries.
-   Add automated data-drift and model-performance monitoring.

## Acknowledgements

-   [OpenLigaDB](https://www.openligadb.de/) for football match data.
-   The Python, MySQL, scikit-learn, Plotly, and Streamlit communities
    for the tools used in this project.

------------------------------------------------------------------------

**Project:** Bundesliga Match Intelligence\
**Repository:** `bundesliga-match-intelligence`
