import type { FormEvent } from "react";

import { useCallback, useEffect, useState } from "react";

type HealthPayload = Record<string, string>;

async function fetchJson<T>(
  path: string,
  options?: RequestInit,
): Promise<{ ok: boolean; status: number; data: T | null }> {
  try {
    const res = await fetch(path, {
      headers: {
        ...(options?.body ? { "Content-Type": "application/json" } : {}),
        ...options?.headers,
      },
      ...options,
    });
    const text = await res.text();
    let data: T | null = null;

    try {
      data = text ? (JSON.parse(text) as T) : null;
    } catch {
      /* plain text response */
    }
    return { ok: res.ok, status: res.status, data };
  } catch {
    return { ok: false, status: 0, data: null };
  }
}

export function App() {
  const [health, setHealth] = useState<HealthPayload | null>(null);

  const [healthErr, setHealthErr] = useState<string | null>(null);

  const [loading, setLoading] = useState(false);

  const [routeResult, setRouteResult] = useState<string | null>(null);

  const refreshHealth = useCallback(async () => {
    setHealthErr(null);

    const res = await fetchJson<HealthPayload>("/health/ready");

    if (!res.ok || !res.data) {
      setHealth(null);

      setHealthErr(`HTTP ${res.status || "network"}`);

      return;
    }

    setHealth(res.data);
  }, []);

  useEffect(() => {
    void refreshHealth();
  }, [refreshHealth]);

  const runSmokeRoute = async (ev: FormEvent) => {
    ev.preventDefault();

    setLoading(true);

    setRouteResult(null);

    const body = {
      customer: { tier: "premium", balance_minor: 925_987, overdue_days: 0 },

      base_charge_minor: 245_876,

      discounts: ["VIPFAST"],

      discounts_cap_minor: 88_883,

      velocity_score: 0.95,

      sanctioned_hit: false,

      rollup_minors: [12_344, -8, 5_987],

      request_id: `ui-smoke-${crypto.randomUUID()}`,
    };

    const res = await fetchJson<unknown>("/api/v1/payments/route", {

      method: "POST",

      body: JSON.stringify(body),
    });

    setRouteResult(JSON.stringify({ status: res.status, body: res.data }, null, 2));

    setLoading(false);
  };

  return (
    <div className="app">
      <header>
        <h1>Whitebox metrics console</h1>

        <p>Stage 1 — React SPA with Nginx (compose) or Vite dev proxy to the Python API.</p>

        <div className="links">
          <a href="/docs" target="_blank" rel="noreferrer">
            Swagger UI
          </a>

          <a href="/openapi.json" target="_blank" rel="noreferrer">
            OpenAPI JSON
          </a>
        </div>
      </header>

      <div className="grid two">
        <section className="card">
          <h2>Readiness</h2>

          {health?.status === "ready" ? (
            <p className="status-ok">API + Redis path healthy.</p>
          ) : (
            <p className={healthErr ? "status-fail" : undefined}>{healthErr ?? "Checking…"}</p>
          )}

          <button type="button" onClick={() => void refreshHealth()}>
            Retry health
          </button>

          {health ? <pre className="raw">{JSON.stringify(health, null, 2)}</pre> : null}
        </section>

        <section className="card">
          <h2>Payment smoke</h2>

          <form onSubmit={(e) => void runSmokeRoute(e)}>
            <p style={{ marginTop: 0, color: "#475569", fontSize: "0.925rem" }}>
              POST sample payload to <code>/api/v1/payments/route</code>
            </p>

            <button type="submit" disabled={loading}>
              {loading ? "Running…" : "Run routed payment"}
            </button>
          </form>

          {routeResult ? <pre className="raw">{routeResult}</pre> : null}
        </section>
      </div>
    </div>
  );
}
