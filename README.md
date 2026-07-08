# AX-SCM

SCM Control Tower Streamlit app for demand planning, supply planning, inventory/shipment KPI, purchase control, issue/risk management, and action tracking.

## Run Locally

```bash
cd scm-portal
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py --server.port 8502
```

For deployment details, see [DEPLOYMENT.md](DEPLOYMENT.md).
