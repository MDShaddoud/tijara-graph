# Tijara-Graph

> **Principle:** AI reads documents and explains cases; deterministic models and thresholds make the decision; a human officer signs off.

![CI](https://github.com/MDShaddoud/tijara-graph/actions/workflows/ci.yml/badge.svg)

## Status

| Component | Designed | Built | Validated |
|---|---|---|---|
| Data pipeline + transaction baseline | ✅ | ✅ | ✅ (synthetic benchmark) |
| Graph features, calibration, alert triage | ✅ | ⏳ | — |
| Document extraction, agents, regulatory RAG | ✅ | ⏳ | — |

Not used in production by any institution.


## Results so far (transaction-only baseline, 5 seeds)

| Evaluation | F1 | PR-AUC |
|---|---|---|
| Standard protocol (60/20/20 time split) | 18.3 ± 1.1 | 9.6 |
| Clean (tail artefact removed) | 11.6 ± 1.1 | 5.0 |

## Live API

Deployed on Azure Container Apps (UAE North), scale-to-zero, so the first request after idle can take a few seconds.

- Health: https://tijara-api.jollywater-590fdc3b.uaenorth.azurecontainerapps.io/health
- Interactive docs: https://tijara-api.jollywater-590fdc3b.uaenorth.azurecontainerapps.io/docs

## Key findings

- **Tail artefact:** after 10 Sep, normal activity stops and 59% of the remaining 1,108 transactions are laundering. It inflates F1 by about 58%, so both numbers are reported.
- **Account keys:** bank codes differ between files (`010` vs `10`); normalising them took the cross-file match from 0% to 100%.
- **Class weighting broke the model** (43,623 rows scored ≥ 0.99). It was removed; thresholds are chosen on the validation precision-recall curve.

**Methods and derivations:** [docs/methods.md](docs/methods.md)

## Stack

Python · PostgreSQL (Docker) · pandas · LightGBM · scikit-learn · MLflow

## Roadmap

Graph features → calibration and cost-based alert triage → trade layer → LangGraph agents over MCP tools.

## Data

IBM Transactions for Anti Money Laundering (Altman et al., 2023), Kaggle, CDLA-Sharing-1.0. **Not included in this repo.**