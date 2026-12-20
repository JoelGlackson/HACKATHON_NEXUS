"""Supplier risk & performance insights derived strictly from historical supplier delivery records."""
from __future__ import annotations

from suppliers.models import Supplier
from suppliers.scorecard import compute_supplier_scorecard


def generate_supplier_insights() -> list[dict]:
    insights = []
    for supplier in Supplier.objects.filter(is_active=True).prefetch_related("deliveries", "purchase_orders"):
        sc = compute_supplier_scorecard(supplier)
        if sc["data_sufficiency"] == "insufficient_data":
            continue

        score = sc["overall_reliability_score"]
        if sc["on_time_delivery_pct"] is not None and sc["on_time_delivery_pct"] < 70:
            insights.append(
                {
                    "supplier_id": sc["supplier_id"],
                    "supplier_code": sc["supplier_code"],
                    "supplier_name": sc["supplier_name"],
                    "severity": "high" if sc["on_time_delivery_pct"] < 50 else "medium",
                    "type": "recurring_delay",
                    "title": f"Frequent delivery delays — {sc['supplier_name']}",
                    "explanation": (
                        f"On-time delivery rate is {sc['on_time_delivery_pct']}% across "
                        f"{sc['total_deliveries_recorded']} recorded delivery(s) with average delay "
                        f"{sc['average_delay_days']} day(s)."
                    ),
                    "recommended_action": "Increase safety buffer lead time or allocate backup POs to a higher-ranked supplier.",
                    "data_sufficiency": sc["data_sufficiency"],
                }
            )
        if sc["rejection_pct"] is not None and sc["rejection_pct"] >= 5:
            insights.append(
                {
                    "supplier_id": sc["supplier_id"],
                    "supplier_code": sc["supplier_code"],
                    "supplier_name": sc["supplier_name"],
                    "severity": "high" if sc["rejection_pct"] >= 15 else "medium",
                    "type": "quality_issue",
                    "title": f"Elevated quality rejections — {sc['supplier_name']}",
                    "explanation": f"Quality rejection rate is {sc['rejection_pct']}% (acceptance: {sc['quality_acceptance_pct']}%).",
                    "recommended_action": "Schedule GSM/quality inspection before dispatch from this mill.",
                    "data_sufficiency": sc["data_sufficiency"],
                }
            )
        if score is not None and score >= 85 and sc["data_sufficiency"] == "sufficient":
            insights.append(
                {
                    "supplier_id": sc["supplier_id"],
                    "supplier_code": sc["supplier_code"],
                    "supplier_name": sc["supplier_name"],
                    "severity": "low",
                    "type": "top_performer",
                    "title": f"Reliable partner — {sc['supplier_name']}",
                    "explanation": f"Overall reliability score is {score}/100 ({sc['rating_band']}) across {sc['total_deliveries_recorded']} deliveries.",
                    "recommended_action": "Candidate for preferred long-term rate contract.",
                    "data_sufficiency": sc["data_sufficiency"],
                }
            )

    sev_rank = {"high": 0, "medium": 1, "low": 2}
    insights.sort(key=lambda x: sev_rank.get(x["severity"], 3))
    return insights
