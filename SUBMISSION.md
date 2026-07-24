Digital Heroes SDE Assignment Submission — Task A (Page Pulse)

- **Task**: TASK A — Production-grade Page Pulse (URL Audit Service)
- **Tech Stack**: Python 3.12, FastAPI, Pydantic v2, HTTPX, Pytest, Docker, GitHub Actions CI
- **Public GitHub Repository**: https://github.com/RashmiKumari13/Software-task
- **Live Deployed Service URL**: `https://page-pulse-service.onrender.com` *(Generated upon clicking 'Deploy' on Render)*

Features & Architecture:
- Python 3.12 + FastAPI + Pydantic v2 + HTTPX async audit engine.
- SSRF protection (blocking loopbacks, RFC1918 private subnets, cloud metadata IPs).
- Configurable Thread-Safe In-Memory TTL Cache (5 min window, X-Cache HIT/MISS).
- Client IP Sliding Window Rate Limiting (X-RateLimit-* headers, HTTP 429).
- Structured JSON logging with request ID correlation (X-Request-ID).
- 18/18 Pytest unit & integration tests + GitHub Actions CI workflow.
- Responsive Dark Mode UI Dashboard with mandatory credit line in footer:
  "Built for Digital Heroes Training Task" linked to https://digitalheroesco.com