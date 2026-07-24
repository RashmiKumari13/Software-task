# ⚡ Page Pulse — Production-Grade URL Audit Service

> **TASK A — Production-Grade Page Pulse**  
> Built for [Digital Heroes Training Task](https://digitalheroesco.com).

Page Pulse is an asynchronous, high-resilience, production-grade URL audit microservice built with **Python 3.12**, **FastAPI**, **Pydantic v2**, and **HTTPX**. It performs deep URL verification—evaluating HTTP status codes, latency, security headers (`HSTS`, `CSP`, `X-Frame-Options`), SEO tags (`title`, `meta description`, `h1`, OpenGraph), and SSL/TLS certificate validity to compute a weighted **Pulse Score (0–100)** and letter grade.

---

## 🌟 Key Features & Architectural Resilience

1. **Strict Input Validation & SSRF Protection**:
   - Validates URL syntax and protocols (`http://` and `https://`).
   - Prevents Server-Side Request Forgery (SSRF) by resolving hostnames and blocking access to private IPv4/IPv6 address ranges (`127.0.0.1`, `10.x.x.x`, `172.16.x.x`, `192.168.x.x`), loopback, and cloud metadata endpoints (`169.254.169.254`).

2. **Configurable In-Memory TTL Cache**:
   - Repeat audits for the same URL within a configurable window (default: 5 minutes) are served instantly from an async thread-safe LRU cache without refetching.
   - Includes `X-Cache: HIT` / `X-Cache: MISS` headers and support for `force_refresh=true`.

3. **Client IP Rate Limiting**:
   - Implements a sliding-window rate limiter per client IP address.
   - Returns standard `HTTP 429 Too Many Requests` with `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`, and `Retry-After` headers.

4. **Structured JSON Logging with Request IDs**:
   - Every request is tagged with a unique `X-Request-ID` (UUID).
   - Structured JSON logs correlate incoming requests, cache hits/misses, performance metrics, and exceptions.

5. **Concurrency Limits & Timeouts**:
   - Uses `asyncio.Semaphore` (`MAX_CONCURRENT_AUDITS=10`) to prevent server exhaustion under heavy loads.
   - External requests enforce strict `AbortController`/`httpx` timeouts (`REQUEST_TIMEOUT_SECONDS=8.0`).

6. **Interactive Dashboard UI**:
   - Embedded glassmorphism dark-mode Web UI with dynamic circular score meters and detailed metric breakdowns.
   - Includes the required credit line: *"Built for Digital Heroes Training Task"* linked to `digitalheroesco.com`.

---

## 🛠️ Technology Stack

| Layer | Technology |
|---|---|
| **Language & Framework** | Python 3.12+, FastAPI, Uvicorn |
| **Validation** | Pydantic v2, Pydantic Settings |
| **HTTP Client & Parsing** | HTTPX (Async), BeautifulSoup4 |
| **Caching** | Async Thread-Safe In-Memory LRU Cache |
| **Logging & Correlation** | Python JSON Logger (`python-json-logger`), `contextvars` |
| **Rate Limiting** | Custom Sliding Window Rate Limiter Middleware |
| **Testing** | Pytest, pytest-asyncio, pytest-cov, HTTPX TestClient |
| **Containerization** | Docker, Docker Compose |
| **CI/CD** | GitHub Actions (`.github/workflows/ci.yml`) |

---

## 📖 API Contract & Specification

Interactive OpenAPI documentation is available at `/docs` (Swagger UI) or `/redoc`.

### 1. Perform URL Audit (`POST /api/v1/audit`)

**Request Header**: `Content-Type: application/json`  
**Request Body**:
```json
{
  "url": "https://example.com",
  "force_refresh": false
}
```

**Response Header**:
- `X-Request-ID`: `req_1743f6db7592`
- `X-Cache`: `HIT` | `MISS`
- `X-RateLimit-Limit`: `30`
- `X-RateLimit-Remaining`: `29`

**Response Payload (`HTTP 200 OK`)**:
```json
{
  "id": "audit_a1b2c3d4e5f6",
  "url": "https://example.com",
  "status_code": 200,
  "status_text": "OK",
  "pulse_score": 95,
  "grade": "A+",
  "security": {
    "score": 100,
    "strict_transport_security": true,
    "content_security_policy": true,
    "x_frame_options": true,
    "x_content_type_options": true,
    "referrer_policy": true,
    "permissions_policy": true,
    "missing_headers": []
  },
  "seo": {
    "score": 90,
    "title": "Example Domain",
    "meta_description": "Example Domain for illustrative examples in documents.",
    "h1_count": 1,
    "has_open_graph": false,
    "has_canonical": true,
    "canonical_url": "https://example.com"
  },
  "ssl": {
    "is_secure": true,
    "valid": true,
    "issuer": "DigiCert Inc",
    "days_until_expiration": 180,
    "error": null
  },
  "performance": {
    "response_time_ms": 142.5,
    "content_length_bytes": 1256,
    "content_type": "text/html; charset=UTF-8",
    "redirect_count": 0,
    "final_url": "https://example.com",
    "is_compressed": true
  },
  "cached": false,
  "audited_at": "2026-07-24T20:40:00Z",
  "request_id": "req_1743f6db7592"
}
```

---

### 2. Convenience Audit (`GET /api/v1/audit`)

**Query Parameters**:
- `url` (required): Target URL string.
- `force_refresh` (optional): `true` | `false`.

```bash
curl -X GET "http://localhost:8000/api/v1/audit?url=https://github.com"
```

---

### 3. Service Health Check (`GET /api/v1/health`)

**Response Payload (`HTTP 200 OK`)**:
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "timestamp": "2026-07-24T20:40:00Z",
  "uptime_seconds": 124.5,
  "cache_stats": {
    "hits": 12,
    "misses": 4,
    "hit_ratio": 0.75,
    "total_items": 4,
    "max_items": 1000,
    "ttl_seconds": 300
  }
}
```

---

### 4. Error Responses (`HTTP 400 / 429 / 504 / 500`)

All errors conform to a unified structured JSON schema:

```json
{
  "error": {
    "code": "SSRF_PROTECTION_ERROR",
    "message": "Domain '127.0.0.1' is forbidden for security (SSRF Protection).",
    "details": null,
    "request_id": "req_88f2910a",
    "timestamp": "2026-07-24T20:40:00Z"
  }
}
```

---

## 💻 Local Setup & Development

### 1. Prerequisites
- Python 3.12+
- Git

### 2. Installation
```bash
# Clone the repository
git clone https://github.com/your-username/page-pulse.git
cd page-pulse

# Create and activate virtual environment
python -m venv venv
# On Windows:
.\venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Running Locally
```bash
# Start development server
uvicorn app.main:app --reload --port 8000
```
Open [http://localhost:8000](http://localhost:8000) in your browser to view the interactive UI dashboard, or visit [http://localhost:8000/docs](http://localhost:8000/docs) for the OpenAPI documentation.

---

## 🧪 Testing & CI

Run the complete test suite with line coverage:
```bash
pytest -v --cov=app --cov-report=term-missing
```

### GitHub Actions CI
The included `.github/workflows/ci.yml` pipeline automatically runs linting and pytest on every `push` and `pull_request` to ensure zero regressions.

---

## 🐳 Docker & Production Deployment

### Option 1: Docker & Docker Compose
```bash
# Build and start container
docker-compose up -d --build

# View logs
docker-compose logs -f
```

### Option 2: Render / Railway / Koyeb Deployment
1. Push this repository to GitHub.
2. Connect your repository to **Render** or **Railway**.
3. Select **Python** runtime or **Docker**.
4. Set Build Command: `pip install -r requirements.txt`
5. Set Start Command: `uvicorn app.main:app --host 0.0.0.0 --port 8000`
6. Deploy!

---

## 📜 Credit & Verification
Built for **Digital Heroes Training Task** • Linked to [digitalheroesco.com](https://digitalheroesco.com).
