# Architecture Validation Model (AVM)
### AI-Powered Software Architecture Validation Engine

---

## What It Does

You describe a software architecture in plain text. AVM validates it against architectural best practices and returns:

- ✅ / ❌ / ⚠️ check results for each rule
- Quality scores (Scalability, Reliability, Security, Cost, Maintainability)
- Overall verdict: `APPROVED` / `NEEDS_WORK` / `CRITICAL_ISSUES`
- AI-generated analysis and recommendations (powered by Ollama locally)

---

## Project Structure

```
avm/
├── main.py            # FastAPI app entry point
├── models.py          # Pydantic data models
├── input_parser.py    # Extracts context from free-text input
├── rule_engine.py     # 15 deterministic architecture rules
├── quality_scorer.py  # Scores 5 quality attributes (0-10)
├── llm_reasoner.py    # Ollama LLM integration (AI reasoning layer)
├── orchestrator.py    # Combines all layers into a pipeline
├── routers/
│   └── validate.py    # API endpoints
├── test_engine.py     # Test script (no server needed)
└── requirements.txt
```

---

## Setup

### 1. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 2. Install and run Ollama (for AI analysis)

```bash
# Install Ollama from https://ollama.com
ollama pull llama3        # or mistral, phi3, gemma2
ollama serve              # starts Ollama on localhost:11434
```

> If Ollama is not running, AVM still works — it falls back to rule-based analysis only.

### 3. Run the API server

```bash
python main.py
```

API will be available at: `http://localhost:8000`
Interactive docs at: `http://localhost:8000/docs`

---

## Usage

### Option A — Run tests directly (no server needed)

```bash
python test_engine.py
```

### Option B — Call the API

```bash
curl -X POST http://localhost:8000/api/validate \
  -H "Content-Type: application/json" \
  -d '{
    "description": "We are building a real-time messaging app for 500000 users using HTTP polling, a single MySQL instance, no load balancer, deployed on one server.",
    "expected_users": 500000,
    "real_time": true,
    "high_availability": true,
    "architecture_style": "monolith"
  }'
```

### Option C — Use the interactive Swagger UI

Open `http://localhost:8000/docs` and use the `/api/validate` endpoint.

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/validate` | Validate an architecture |
| GET | `/api/rules` | List all validation rules |
| GET | `/api/example` | Get example input payloads |
| GET | `/health` | Health check |

---

## Input Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `description` | string | ✅ | Free-text architecture description |
| `expected_users` | int | ❌ | Number of expected users |
| `real_time` | bool | ❌ | Does the system need real-time features? |
| `high_availability` | bool | ❌ | Is HA required? |
| `global_users` | bool | ❌ | Are users globally distributed? |
| `architecture_style` | string | ❌ | microservices / monolith / serverless / event-driven |
| `budget` | string | ❌ | low / medium / high |

---

## Implemented Rules (15)

1. Load Balancer presence at scale
2. Real-time protocol (WebSockets vs HTTP polling)
3. Single point of failure detection
4. Database replication for HA
5. CDN for global users
6. API Gateway for microservices
7. Stateless session management
8. Caching strategy at scale
9. Security basics (Auth + HTTPS)
10. Monitoring & Observability
11. Message queue for microservices
12. Database choice suitability
13. Architecture complexity vs scale
14. Serverless + real-time conflict
15. Backup & disaster recovery

---

## Changing the Ollama Model

Edit `llm_reasoner.py`:

```python
DEFAULT_MODEL = "llama3"   # Change to: mistral, phi3, gemma2, codellama, etc.
```

---

## Next Steps (Phase 2)

- [ ] Add more rules (50+ target)
- [ ] Build RAG knowledge base with ChromaDB
- [ ] Add architecture diagram generation (Mermaid)
- [ ] Build React frontend
- [ ] Add PDF/DOCX report export
