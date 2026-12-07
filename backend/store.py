"""SQLite inspection history, KPI aggregation, CSV export, and fail-safe alert store."""

from __future__ import annotations

import csv
import io
import json
import sqlite3
from pathlib import Path
from typing import Any

SCHEMA = """
CREATE TABLE IF NOT EXISTS inspections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    part_id INTEGER NOT NULL,
    verdict TEXT NOT NULL,
    defects_json TEXT NOT NULL,
    confidence REAL NOT NULL,
    fail_safe INTEGER NOT NULL DEFAULT 0,
    reason TEXT NOT NULL DEFAULT '',
    reject_sent INTEGER NOT NULL DEFAULT 0,
    reject_acked INTEGER NOT NULL DEFAULT 0,
    inspected_at REAL NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    severity TEXT NOT NULL,
    code TEXT NOT NULL,
    message TEXT NOT NULL,
    part_id INTEGER,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


class InspectionStore:
    """Thread-safe SQLite store for inspection verdicts and operational alerts."""

    def __init__(self, db_path: str | Path = "./inspections.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.executescript(SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def record_inspection(
        self,
        part_id: int,
        verdict: str,
        defects: tuple[str, ...],
        confidence: float,
        timestamp_s: float,
        fail_safe: bool = False,
        reason: str = "",
        reject_sent: bool = False,
        reject_acked: bool = False,
    ) -> int:
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO inspections
                    (part_id, verdict, defects_json, confidence, fail_safe, reason, reject_sent, reject_acked, inspected_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    part_id,
                    verdict,
                    json.dumps(list(defects)),
                    float(confidence),
                    int(fail_safe),
                    reason,
                    int(reject_sent),
                    int(reject_acked),
                    float(timestamp_s),
                ),
            )
            conn.commit()
            return int(cur.lastrowid)

    def mark_reject_status(self, row_id: int, reject_sent: bool, reject_acked: bool) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE inspections SET reject_sent = ?, reject_acked = ? WHERE id = ?",
                (int(reject_sent), int(reject_acked), row_id),
            )
            conn.commit()

    def record_alert(self, severity: str, code: str, message: str, part_id: int | None = None) -> int:
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO alerts (severity, code, message, part_id) VALUES (?, ?, ?, ?)",
                (severity, code, message, part_id),
            )
            conn.commit()
            return int(cur.lastrowid)

    def list_inspections(self, verdict: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
        sql = "SELECT * FROM inspections"
        params: list[Any] = []
        if verdict in ("OK", "NOK"):
            sql += " WHERE verdict = ?"
            params.append(verdict)
        sql += " ORDER BY id DESC LIMIT ?"
        params.append(limit)
        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        result: list[dict[str, Any]] = []
        for row in rows:
            item = dict(row)
            item["defects"] = json.loads(item.pop("defects_json"))
            item["fail_safe"] = bool(item["fail_safe"])
            item["reject_sent"] = bool(item["reject_sent"])
            item["reject_acked"] = bool(item["reject_acked"])
            result.append(item)
        return result

    def list_alerts(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM alerts ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [dict(r) for r in rows]

    def get_kpis(self) -> dict[str, Any]:
        with self._connect() as conn:
            total = conn.execute("SELECT COUNT(*) FROM inspections").fetchone()[0]
            ok_count = conn.execute("SELECT COUNT(*) FROM inspections WHERE verdict = 'OK'").fetchone()[0]
            nok_count = conn.execute("SELECT COUNT(*) FROM inspections WHERE verdict = 'NOK'").fetchone()[0]
            alert_count = conn.execute("SELECT COUNT(*) FROM alerts").fetchone()[0]
            defect_rows = conn.execute("SELECT defects_json FROM inspections WHERE verdict = 'NOK'").fetchall()

        by_defect: dict[str, int] = {}
        for row in defect_rows:
            for d in json.loads(row[0]):
                by_defect[d] = by_defect.get(d, 0) + 1

        defect_rate = round((nok_count / total) * 100.0, 2) if total else 0.0
        return {
            "total_inspected": total,
            "ok_count": ok_count,
            "nok_count": nok_count,
            "defect_rate_pct": defect_rate,
            "by_defect": by_defect,
            "alerts_count": alert_count,
        }

    def export_csv(self) -> str:
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(
            ["id", "part_id", "verdict", "defects", "confidence", "fail_safe", "reject_sent", "reject_acked", "reason", "created_at"]
        )
        for row in self.list_inspections(limit=10000):
            writer.writerow(
                [
                    row["id"],
                    row["part_id"],
                    row["verdict"],
                    ";".join(row["defects"]),
                    row["confidence"],
                    row["fail_safe"],
                    row["reject_sent"],
                    row["reject_acked"],
                    row["reason"],
                    row["created_at"],
                ]
            )
        return buf.getvalue()
