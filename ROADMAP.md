# Vigil — Roadmap

Planned improvements and features. For active tracking see [GitHub Issues](https://github.com/AtLongLastAnalytics/vigil/issues).

---

## v0.1.0 — Current Release

| Feature | Status |
|---------|--------|
| Synapse pipeline run fetching | ✅ Shipped |
| HTML email report via Azure Communication Services | ✅ Shipped |
| Managed identity authentication (Synapse, blob, ACS) | ✅ Shipped |
| CSV snapshot archiving to blob storage | ✅ Shipped |
| Configurable schedule via `MONITOR_SCHEDULE` env var | ✅ Shipped |
| Structured logging with Application Insights custom dimensions | ✅ Shipped |
| Terraform IaC for one-shot Azure provisioning | ✅ Shipped |
| GitHub Actions CI/CD with SHA-pinned actions and environment gate | ✅ Shipped |
| pytest suite with shared fixtures (`conftest.py`) | ✅ Shipped |
| GitHub issue/PR templates and CODEOWNERS | ✅ Shipped |

---

## v0.2.0 — Alerting

| Feature | Description |
|---------|-------------|
| Alert on consecutive failures | Configurable threshold — send urgent email if same pipeline fails N times in a row |
| Duration anomaly detection | Flag runs that take significantly longer than their historical average |
| Run trend summary | Add week-over-week pass/fail trend to email report |

---

## v0.3.0 — Flexibility

| Feature | Description |
|---------|-------------|
| Pipeline name filtering | Include/exclude specific pipelines via config (`PIPELINE_INCLUDE`, `PIPELINE_EXCLUDE`) |
| Multiple workspaces | Monitor more than one Synapse workspace per function invocation |
| Teams/Slack webhook | Optional notification channel alongside email |

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for code style, testing, and PR guidelines.
