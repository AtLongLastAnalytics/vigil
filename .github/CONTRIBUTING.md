# Contributing to Vigil

Thank you for your interest in contributing! This project is maintained by [AtLongLast Analytics](https://github.com/AtLongLastAnalytics) and welcomes community contributions.

---

## Getting Started

1. Fork the repository and clone your fork
2. Follow the local development setup in [README.md](README.md)
3. Create a feature branch: `git checkout -b feature/my-feature`

---

## Code Style

- **Python 3.12+** required
- **PEP 8** compliance enforced via [ruff](https://docs.astral.sh/ruff/)
- Line length: 120 characters
- Run before committing:

```bash
uv run ruff check .
uv run ruff check --fix .
```

---

## Testing

This project uses **pytest**. All new code must include tests.

```bash
# Run full test suite
uv run pytest tests/ -v

# Run a specific test file
uv run pytest tests/test_config.py -v
```

Tests live in `tests/` and follow the naming convention `test_*.py`. Mock all external Azure SDK calls — tests must run without Azure credentials.

---

## Pull Request Guidelines

- PRs must pass all `pytest` tests and `ruff` linting (enforced by GitHub Actions)
- Keep PRs focused — one feature or fix per PR
- Include relevant tests for any new functionality
- Update `README.md` if you add or change configuration variables
- Reference any related issues in the PR description

---

## Reporting Issues

Open an issue on [GitHub Issues](https://github.com/AtLongLastAnalytics/vigil/issues). Include:
- What you expected to happen
- What actually happened
- Relevant log output or error messages
- Your environment (Python version, OS, Azure Functions Core Tools version)

---

## Reporting Security Vulnerabilities

Please do not report security vulnerabilities in public issues. Follow the private disclosure process in [SECURITY.md](SECURITY.md).

---

## License

By contributing, you agree your contributions will be licensed under the [Apache 2.0 License](LICENSE).
