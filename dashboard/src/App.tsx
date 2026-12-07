import { useEffect, useState } from "react";

interface Kpis {
  total_inspected: number;
  ok_count: number;
  nok_count: number;
  defect_rate_pct: number;
  by_defect: Record<string, number>;
  alerts_count: number;
}

interface InspectionRecord {
  id: number;
  part_id: number;
  verdict: "OK" | "NOK";
  defects: string[];
  confidence: number;
  fail_safe: boolean;
  reject_sent: boolean;
  reject_acked: boolean;
  reason: string;
  created_at: string;
}

interface AlertRecord {
  id: number;
  severity: string;
  code: string;
  message: string;
  part_id: number | null;
  created_at: string;
}

export default function App() {
  const [kpis, setKpis] = useState<Kpis | null>(null);
  const [items, setItems] = useState<InspectionRecord[]>([]);
  const [alerts, setAlerts] = useState<AlertRecord[]>([]);
  const [filter, setFilter] = useState<"ALL" | "OK" | "NOK">("ALL");
  const [frameKey, setFrameKey] = useState<number>(Date.now());
  const [busy, setBusy] = useState(false);

  async function refresh() {
    const query = filter === "ALL" ? "" : `?verdict=${filter}`;
    const [kRes, iRes, aRes] = await Promise.all([
      fetch("/api/kpis"),
      fetch(`/api/inspections${query}`),
      fetch("/api/alerts")
    ]);
    if (kRes.ok) setKpis(await kRes.json());
    if (iRes.ok) setItems((await iRes.json()).items ?? []);
    if (aRes.ok) setAlerts((await aRes.json()).items ?? []);
  }

  useEffect(() => {
    void refresh();
  }, [filter]);

  async function triggerSimulation(failAck = false) {
    setBusy(true);
    try {
      await fetch("/api/simulate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ simulate_actuator_failure: failAck })
      });
      setFrameKey(Date.now());
      await refresh();
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="shell">
      <header className="topbar">
        <div>
          <p className="eyebrow">PFA // ING GII · REAL-TIME QUALITY SUPERVISION</p>
          <h1>Vision Quality Inspection HMI</h1>
        </div>
        <div className="actions">
          <button disabled={busy} onClick={() => void triggerSimulation(false)}>
            {busy ? "Running Batch..." : "Simulate Conveyor Batch"}
          </button>
          <a className="btn-secondary" href="/api/export.csv">
            Export CSV
          </a>
        </div>
      </header>

      <section className="kpi-grid">
        <article className="card">
          <span>TOTAL INSPECTED</span>
          <strong>{kpis?.total_inspected ?? 0}</strong>
        </article>
        <article className="card ok">
          <span>OK PARTS</span>
          <strong>{kpis?.ok_count ?? 0}</strong>
        </article>
        <article className="card nok">
          <span>NOK REJECTED</span>
          <strong>{kpis?.nok_count ?? 0}</strong>
        </article>
        <article className="card warn">
          <span>DEFECT RATE</span>
          <strong>{kpis?.defect_rate_pct ?? 0}%</strong>
        </article>
      </section>

      <main className="main-grid">
        <section className="panel">
          <h2>Annotated Trigger-Zone Feed</h2>
          <img
            className="feed"
            src={`/api/frame.jpg?ts=${frameKey}`}
            alt="Annotated conveyor inspection frame"
          />
          {kpis && Object.keys(kpis.by_defect).length > 0 && (
            <div className="chips">
              {Object.entries(kpis.by_defect).map(([name, count]) => (
                <span key={name} className="chip">
                  {name}: {count}
                </span>
              ))}
            </div>
          )}
        </section>

        <section className="panel">
          <h2>Fail-Safe Alerts ({alerts.length})</h2>
          {alerts.length === 0 ? (
            <p className="muted">No active actuator or vision fail-safe alerts.</p>
          ) : (
            <ul className="alert-list">
              {alerts.map((a) => (
                <li key={a.id}>
                  <strong>[{a.code}]</strong> {a.message}
                </li>
              ))}
            </ul>
          )}
        </section>
      </main>

      <section className="panel">
        <div className="panel-header">
          <h2>Inspection History</h2>
          <div className="filters">
            {(["ALL", "OK", "NOK"] as const).map((v) => (
              <button
                key={v}
                className={filter === v ? "active" : ""}
                onClick={() => setFilter(v)}
              >
                {v}
              </button>
            ))}
          </div>
        </div>
        <table>
          <thead>
            <tr>
              <th>Part #</th>
              <th>Verdict</th>
              <th>Defects</th>
              <th>Confidence</th>
              <th>Reject ACK</th>
              <th>Notes</th>
            </tr>
          </thead>
          <tbody>
            {items.map((row) => (
              <tr key={row.id}>
                <td>#{row.part_id}</td>
                <td className={row.verdict === "OK" ? "text-ok" : "text-nok"}>{row.verdict}</td>
                <td>{row.defects.length ? row.defects.join(", ") : "—"}</td>
                <td>{row.confidence.toFixed(2)}</td>
                <td>{row.verdict === "OK" ? "—" : row.reject_acked ? "ACK" : "FAIL"}</td>
                <td>{row.reason}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
