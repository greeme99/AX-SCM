# AX-SCM Deployment

This repository is prepared for Streamlit Community Cloud deployment from GitHub.

## Streamlit Community Cloud

Use these values when creating the app:

- Repository: `greeme99/AX-SCM`
- Branch: `main`
- Main file path: `scm-portal/app.py`
- Python version: `3.12`
- Optional app URL: `ax-scm`

If the custom URL is available, the app URL will be:

```text
https://ax-scm.streamlit.app
```

If the custom URL is not available, Streamlit assigns a unique URL based on the GitHub repository and entrypoint path.

## Pre-deploy Checks

Run from the repository root:

```bash
cd "/Users/greeme/Claude/workspace/AX-SCM"
(cd scm-portal && .venv/bin/python -m unittest discover -s tests -v)
scm-portal/.venv/bin/streamlit run scm-portal/app.py --server.port 8502
```

## GitHub Actions

The workflow at `.github/workflows/streamlit-ci.yml` runs on every push to `main`.
It installs dependencies, runs unit tests, compiles the app, and starts Streamlit long enough to verify the health endpoint.

## Notes

- Streamlit Community Cloud runs the app from the repository root.
- The entrypoint remains in `scm-portal/app.py`.
- Python dependencies stay in `scm-portal/requirements.txt`.
- Runtime JSON state files under `scm-portal/.streamlit/` are intentionally ignored by git.
