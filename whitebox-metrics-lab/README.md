# White-box Metrics Lab

Synthetic but realistic Python services (billing, discounts, loans, inventory, payment routing, risk, and exception choreography) wired for **statement**, **branch**, and instrumental **path** coverage drills. **v2 layers on an enterprise façade:** Pydantic DTOs with materialised JSON Schemas, synchronous **Redis** (idempotency, facet latches, hash projections, **Redis Streams** audit), dependency-injected **FastAPI** ingress, typed settings (`WB_*`), and Dockerised Redis.

The codebase deliberately mixes fully tested corridors, partially covered branches, unreachable predicates, orphaned modules for static dead-code tools, known logic quirks, and `pytest.mark.xfail` negative tests.

## Enterprise architecture

| Concern | Location |
| ------- | -------- |
| **Public contracts** (`PaymentRouteRequest`, inventory DTOs) | [`src/whitebox_lab/schemas/`](src/whitebox_lab/schemas/), exported JSON under [`schemas/json/`](schemas/json/README.md) via `whitebox-export-schemas` |
| **12-factor configuration** | [`src/whitebox_lab/config/settings.py`](src/whitebox_lab/config/settings.py) (.env keys prefixed `WB_`) |
| **Redis integrations** | [`src/whitebox_lab/infrastructure/`](src/whitebox_lab/infrastructure/), [`docker-compose.yml`](docker-compose.yml) |
| **Application services** (orchestration) | [`src/whitebox_lab/services/`](src/whitebox_lab/services/) |
| **HTTP ingress + OpenAPI** | [`src/whitebox_lab/web/`](src/whitebox_lab/web/) |
| **Versioned audit envelope** | [`src/whitebox_lab/domain/envelope.py`](src/whitebox_lab/domain/envelope.py) |

Run the full stack (**Redis + API + SPA + gateway**) locally:

```powershell
docker compose up -d --build
# SPA (Nginx gateway) → http://localhost/
# Raw FastAPI → http://localhost:8080/docs
```

For API-only hacking with local Redis:

```powershell
docker compose up -d redis
whitebox-api
# OpenAPI: http://localhost:8080/openapi.json
```

Full **Stage 1 Docker** notes (multi-stage backends/frontends + CI wiring) → [`BUILD.md`](BUILD.md).

Integration smoke tests (`@pytest.mark.enterprise`) patch Redis with [**fakeredis**](https://github.com/softwaremill/fakeredis-py) — no daemon required on CI laptops.

## Requirements

- **Python 3.11+**
- Dependencies: [`requirements.txt`](requirements.txt)

## Setup

From this directory:

```powershell
pip install -r requirements.txt
pip install -e .
mkdir reports -ea 0
```

`pip install -e .` exposes the package `whitebox_lab` from `src/` and console scripts **`whitebox-api`** + **`whitebox-export-schemas`**.

Copy [.env.example](.env.example) to `.env` if you customise Redis or bind addresses.

## Run tests

```powershell
pytest
```

## Coverage (statement + branch + JSON/HTML)

```powershell
pytest `
  --cov=src/whitebox_lab `
  --cov-branch `
  --cov-report=term-missing `
  --cov-report=json:reports/coverage.json `
  --cov-report=html:reports/htmlcov
```

`.coveragerc` sets **`fail_under = 62`** for local/CI thresholds (tune as needed).

## Complexity and dead-code scans

```powershell
radon cc src/whitebox_lab -j > reports/radon_cc.json
lizard src/whitebox_lab -o reports/lizard_report.txt
vulture src/whitebox_lab > reports/vulture_dead_code.txt
```

Mutation testing (slow; mutates sources — run in a disposable clone if you rely on git cleanliness):

```powershell
mutmut run
mutmut results
```

## Aggregate metrics blob

After tests and scanners have written into `reports/`:

```powershell
python -m whitebox_lab.metrics_exporter --reports-dir reports --repo-root .
```

Produces `reports/whitebox_metrics.json` merging coverage totals, recorded path names, Radon averages, Vulture lines, loop/exception heuristic flags derived from [`path_tracker.py`](src/whitebox_lab/path_tracker.py) exports, and test marker histograms.

### Path tracker instrumentation

Production code records logical steps via `whitebox_lab.path_tracker.TRACKER`:

- `start_path(name)` — `record_step(step)` — `end_path()`
- Session export: [`export_paths_json`](src/whitebox_lab/path_tracker.py) (hooked from `tests/conftest.py`)

Canonical path roots expected by [`metrics_exporter.py`](src/whitebox_lab/metrics_exporter.py) include: `billing_charge`, `billing_rollups`, `discount_codes_apply`, `loan_evaluate`, `loan_refi_delta`, `inventory_adjust`, `risk_transaction_score`, `risk_aggregate`, `payment_route_main`, `payment_prefetch_flag`, `exception_retries_orchestrate`, `exception_file_guard`.

## Notebook

Open [`notebooks/whitebox_metrics_runner.ipynb`](notebooks/whitebox_metrics_runner.ipynb) in Jupyter: run prerequisite cells for tests/coverage/scanners, then build the consolidated metrics DataFrame (`Testing Technique`, `Coverage Type`, `Metric Area`, `Metric Name`, `Description`, `Tool Used`, `Raw Output Source`, `Positive Result`, `Negative Result`, `Pass/Fail`).

## Repository layout

| Path | Purpose |
| --- | --- |
| `src/whitebox_lab/` | Instrumented domains and exporters |
| `tests/positive/` | Happy-path / expected-outcome drills |
| `tests/negative/` | Invalid inputs, boundaries, suppression paths, paired `xfail` |
| `tests/partial/` | Narrow corridors that omit large subgraphs |
| `reports/` | Generated artifacts (coverage, radon, lizard, vulture, paths, aggregates) |
| `schemas/json/` | Regenerated JSON Schemas + `catalog.json` (see README inside) |
| `frontend/` | Stage 1 React + Vite SPA; Nginx gateway image (see [`BUILD.md`](BUILD.md)) |
| `Dockerfile` | Multi-stage backend API image |
| `docker-compose.yml` | Redis + API + web tier |
| [`BUILD.md`](BUILD.md) | Stage 1 container build / compose reference |
| [`Makefile`](Makefile) | `make build-stage-one` / compose shortcuts |
| `tests/enterprise/` | FastAPI / Redis façade tests (`fakeredis`) |

## Metric-to-module mapping

| Coverage family | Typical signals | Representative modules |
| --- | --- | --- |
| **Statement coverage** | simple statements, dead modules, completeness | `billing_engine.py`, `dead_code_module.py` |
| **Branch coverage** | `if`/`elif`/`else`, `match`, boolean combos, contradictory guards | `discount_engine.py`, `risk_engine.py`, `loan_engine.py` |
| **Path coverage (instrumented)** | nested sequences, loops (0 / 1 / n trips), exceptions, multi-call flows | `payment_router.py`, `exception_flows.py`, `path_tracker.py` |

[`metrics_exporter.py`](src/whitebox_lab/metrics_exporter.py) surfaces: `statement_coverage_percent`, `missing_statements`, `branch_coverage_percent`, `missing_branches`, `covered_paths`, `missing_paths`, `unreachable_paths` (step-derived), `dead_code_candidates`, `loop_*_trip_covered` heuristics, `exception_paths_covered`, `multi_function_paths_covered`, test marker totals, `xfailed_negative_tests_count`.

## CI/CD

- **[`.github/workflows/whitebox-metrics.yml`](.github/workflows/whitebox-metrics.yml)** — pytest, coverage gates, Radon/Lizard/Vulture artifacts (often used from a parent monorepo with a `whitebox-metrics-lab/` directory).

- **[`.github/workflows/build-stage-one.yml`](.github/workflows/build-stage-one.yml)** — Stage one Docker builds for backend + SPA (auto-detects nested vs lab-only checkout).
## Design notes / intentional gaps

- **Unreachable / dead code**: `if False:` branches, post-raise lines, contradictory predicates, orphaned symbols in [`dead_code_module.py`](src/whitebox_lab/dead_code_module.py).
- **Bugs**: selected boundaries stay intentionally brittle (`xfail`-documented scenarios, amortization drift) to differentiate automated vs human adjudication.
