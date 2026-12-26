## Day-1 Clean Bootstrap (Zero Seeded Demo Data)

On first boot, the database contains **only** the 19 `id_sequences` prefixes (`ENT`–`LOG`) with `last_val = 0`. Register your real bank domain and first `HIA_CAE` user using the CLI:

```bash
docker compose exec backend python -m app.cli bootstrap-hia \
  --email hia@yourbank.com \
  --domain yourbank.com \
  --name "Head of Internal Audit"
```

## Environment
- **SMTP**: Configure `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS`, `SMTP_FROM` for real OTP and Magic Link delivery via `aiosmtplib`.
- **AI (Zero-Data-Retention / On-Prem)**: Configure `LLM_BASE_URL`, `LLM_MODEL`, and optional `LLM_API_KEY` (Ollama / vLLM / LM Studio / Enterprise API). If unreachable or unset, AI endpoints return `HTTP 503 AI Service Unavailable` — never mock output.
