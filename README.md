[![notebook](https://github.com/lightningmrj/travel-claim-approval-agent/actions/workflows/notebook.yml/badge.svg)](https://github.com/lightningmrj/travel-claim-approval-agent/actions/workflows/notebook.yml)

# Travel Reimbursement Approval Agent

This notebook evaluates travel claims against policy and returns a structured approval decision.

Open `jaymeetpatel.ipynb`. The full README is inside the notebook.

Quick start:
```bash
pip install -r requirements.txt
AGENT_MODE=offline jupyter nbconvert --to notebook --execute --output /tmp/executed.ipynb jaymeetpatel.ipynb
```

The notebook runs offline with no key, and uses Groq when `GROQ_API_KEY` is set.
