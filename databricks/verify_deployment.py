"""Verify live DE-075 Delta tables, reconciliation view, and budget-safe ai_summarize() in swati_konnuri."""

from __future__ import annotations

import argparse
from databricks.sdk import WorkspaceClient


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", default="de075-swati")
    parser.add_argument("--warehouse-id", default="89c9182287adc5fb")
    args = parser.parse_args()

    w = WorkspaceClient(profile=args.profile)
    wid = args.warehouse_id

    queries = [
        ("GOLD LINE KPIS", "SELECT * FROM swati_konnuri.de075_gold.plant_line_kpis_gold"),
        ("RECONCILIATION VIEW (LIMIT 5)", "SELECT * FROM swati_konnuri.de075_gold.vw_mes_erp_reconciliation LIMIT 5"),
        (
            "AI_SUMMARIZE CHECK (LIMIT 1)",
            "SELECT violation_id, root_cause_category, ai_summarize(CONCAT(rule_id, ': ', details), 30) AS ai_summary "
            "FROM swati_konnuri.de075_governance.contract_violations_quarantine LIMIT 1",
        ),
    ]

    for title, sql in queries:
        print(f"\n=== {title} ===")
        resp = w.statement_execution.execute_statement(
            warehouse_id=wid,
            catalog="swati_konnuri",
            statement=sql,
            wait_timeout="50s",
        )
        if resp.result and resp.result.data_array:
            cols = [c.name for c in resp.manifest.schema.columns] if resp.manifest and resp.manifest.schema else []
            print(" | ".join(cols))
            for row in resp.result.data_array:
                print(" | ".join(str(x) for x in row))
        else:
            print(resp.status)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
