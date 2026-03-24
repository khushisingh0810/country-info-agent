# Country Information AI Agent

An AI-powered agent that answers questions about countries using **LangGraph**, **Groq (Llama 3 70B)**, and the [REST Countries API](https://restcountries.com/).

## Architecture

```
POST /ask  ->  FastAPI  ->  LangGraph StateGraph
                                |
                          validate_input
                                |
                         identify_intent  (Groq LLM)
                              / \
                   out-of-scope   in-scope
                        |              |
                  reject_query    invoke_tool  (REST Countries API)
                        |              |
                       END       synthesize_answer  (Groq LLM)
                                       |
                                      END
```

**Nodes:**

| Node | Role |
|---|---|
| `validate_input` | Sanitize input, reject empty / oversized queries |
| `identify_intent` | LLM extracts country names, requested fields, and scope |
| `invoke_tool` | Calls REST Countries API (parallel for multi-country) |
| `synthesize_answer` | LLM formulates a natural-language answer from API data |
| `reject_query` | Polite out-of-scope / unsupported-field response |

## Setup

### 1. Prerequisites

- Python 3.11+
- A free [Groq API key](https://console.groq.com/)

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment

Create a `.env` file in the project root (or edit the existing one):

```
groq_key=gsk_YOUR_GROQ_API_KEY_HERE
```

### 4. Run the server

```bash
uvicorn app.main:app --reload --port 8000
```

The API will be available at `http://localhost:8000`.

## Usage

### Health check

```bash
curl http://localhost:8000/health
```

### Ask a question

```bash
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"query": "What is the population of Germany?"}'
```

**Response:**

```json
{
  "answer": "Germany has a population of approximately 83,240,525.",
  "success": true
}
```

### More examples

```bash
# Currency
curl -X POST http://localhost:8000/ask \
  -d '{"query": "What currency does Japan use?"}' \
  -H "Content-Type: application/json"

# Multiple fields
curl -X POST http://localhost:8000/ask \
  -d '{"query": "What is the capital and population of Brazil?"}' \
  -H "Content-Type: application/json"

# Multi-country comparison
curl -X POST http://localhost:8000/ask \
  -d '{"query": "Compare the population of India and China"}' \
  -H "Content-Type: application/json"

# Out-of-scope (handled gracefully)
curl -X POST http://localhost:8000/ask \
  -d '{"query": "How do I cook pasta?"}' \
  -H "Content-Type: application/json"
```

## Supported Fields

population, capital, currency, languages, region, subregion, area, timezones, flag, borders

## API Documentation

Once the server is running, interactive docs are at:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Edge Case Handling

- **Out-of-scope queries** — politely redirected with suggestions
- **Prompt injection** — structured JSON output parsing; synthesis prompt grounded to data only
- **Misspelled / aliased countries** — LLM normalizes (e.g. "Germeny" -> Germany, "USA" -> United States)
- **Multi-country queries** — parallel API calls, comparative answers
- **API failures** — retry once on 5xx/timeout, per-country error isolation
- **Partial data** — missing fields reported as "not available" instead of errors
- **Empty / oversized input** — rejected before reaching the LLM

## Project Structure

```
Project/
  .env                    # Groq API key
  requirements.txt        # Python dependencies
  README.md               # This file
  app/
    main.py               # FastAPI application
    config.py             # Environment + constants
    state.py              # AgentState TypedDict
    graph.py              # LangGraph StateGraph assembly
    nodes/
      validate.py         # Input validation node
      intent.py           # LLM intent identification
      tool.py             # REST Countries API invocation
      synthesize.py       # LLM answer synthesis
      reject.py           # Out-of-scope response
    tools/
      countries_api.py    # Async httpx API client
```
