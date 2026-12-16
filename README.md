# PulseLoop AI

PulseLoop AI is a Streamlit customer feedback intelligence application. It
combines Groq analysis, Hindsight memory, and local SQLite persistence to help
product teams capture feedback, understand recurring issues, track product
changes, and record evidence-based decisions.

## Features

### Core application

- **Overview:** Metrics, sentiment, channel, theme, and feedback trend analytics.
- **Submit Feedback:** Analyze one feedback entry with Groq and retain it in
  Hindsight.
- **Import Feedback:** Upload and analyze customer feedback from CSV.
- **Memory Intelligence:** Use Hindsight recall and reflection to explore
  recurring complaints and changes over time.
- **Product Updates:** Record releases, affected themes, and explicitly known
  affected customer IDs.
- **Before and After:** Compare feedback around a product update without
  claiming causation.
- **Executive Insights:** Generate a Groq-supported executive brief grounded in
  persisted records.

### Intelligence Lab

- **Issue DNA:** Group differently worded feedback describing related issues.
- **Churn Early-Warning Radar:** Identify repeated negative or high-urgency
  feedback as risk signals, not proven churn predictions.
- **Fix Priority Engine:** Rank issues by frequency, urgency, persistence, and
  customer impact.
- **Customer Memory Timeline:** Show feedback and relevant product updates
  chronologically.
- **What-If Lab:** Calculate hypothetical reductions and label them as
  estimates, not actual outcomes.

### Phase 1-3 capabilities

- **Root Cause Detective:** Generate cautious root-cause hypotheses from
  persisted feedback. Every supporting feedback ID and evidence excerpt is
  validated against SQLite before display.
- **AI Product Roadmap Generator:** Generate evidence-grounded roadmap proposals
  from feedback and product updates. Recommendations are proposals rather than
  confirmed decisions or guaranteed outcomes.
- **Decision Memory:** Create, view, edit, and delete product decisions. Decisions
  link to existing feedback and product updates, with SQLite as the authoritative
  source and Hindsight as supplementary memory.

## Technology stack

- Python 3.15
- Streamlit 1.68
- pandas
- SQLite
- Groq API
- Hindsight API
- python-dotenv
- unittest and pytest

## Project structure

```text
app.py                         Streamlit entry point and navigation
app_pages/                     Streamlit pages
agent.py                       Feedback analysis and memory workflow
analyzer.py                    Groq analysis and structured AI responses
config.py                      Centralized environment configuration
data_store.py                  SQLite persistence and migrations
decision_memory.py             Decision validation helpers
intelligence_lab.py            Intelligence Lab calculations
memory.py                      Hindsight retain, recall, reflect, and decisions
memory_presentation.py         Recall deduplication and grouping
roadmap_generator.py           Roadmap evidence and response validation
root_cause.py                  Root-cause evidence and response validation
tests/                         Unit and Streamlit AppTest coverage
data/pulseloop.db              Local SQLite database; ignored by Git
```

## Installation

1. Clone the repository.
2. Create a virtual environment:

```powershell
python -m venv .venv
```

3. Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

4. Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

## Configuration

Copy `.env.example` to `.env`:

```powershell
Copy-Item .env.example .env
```

Set the following values in `.env`:

```text
HINDSIGHT_API_KEY=your_hindsight_api_key
HINDSIGHT_API_URL=https://api.hindsight.ai
GROQ_API_KEY=your_groq_api_key
```

Never commit `.env` or paste real credentials into documentation, screenshots,
issues, or source control.

The application loads `.env` from the project directory, not from the current
working directory.

## Run the application

From the project directory:

```powershell
.\.venv\Scripts\streamlit.exe run app.py
```

Open the URL shown by Streamlit, normally:

```text
http://localhost:8501
```

## Data storage and memory

### SQLite

SQLite is the authoritative source for:

- Feedback records
- Product updates
- Customer-to-update associations
- Product decisions
- Decision-to-feedback links
- Decision-to-product-update links

The database is created at `data/pulseloop.db`. It is local data and is ignored
by Git. Existing tables and records are preserved by additive migrations.

### Hindsight

Hindsight is supplementary memory:

- Feedback and product updates are retained in the configured bank.
- Decisions are retained as supplementary decision memory.
- Memory intelligence uses recall and reflection.
- Raw recall chunks are preserved alongside extracted semantic text.
- SQLite remains authoritative for record IDs, evidence, decisions, and
  relationships.
- A Hindsight failure does not delete or roll back a successfully saved SQLite
  record.

## Testing

Run the complete unittest suite:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Run the complete pytest suite:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

The tests cover persistence, validation, analytics, memory parsing, Intelligence
Lab calculations, Root Cause Detective, AI Product Roadmap Generator, Decision
Memory, and Streamlit AppTest behavior.

## Safety and limitations

- AI-generated root causes, roadmap recommendations, and impact statements are
  advisory, not proven facts or guaranteed outcomes.
- The Churn Early-Warning Radar reports risk signals, not confirmed churn.
- The What-If Lab produces hypothetical estimates, not forecasts.
- Theme-matched product updates are related suggestions unless a customer
  association is explicitly recorded.
- Hindsight deletion is not automatically performed when a decision is deleted;
  historical Hindsight memory may remain.
- Browser-level visual testing requires a browser automation tool and was not
  included in the project dependencies.
