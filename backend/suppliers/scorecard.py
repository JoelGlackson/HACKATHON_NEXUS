"""Transparent weighted supplier scorecard engine backed strictly by historical delivery records."""
from __future__ import annotations

from django.utils import timezone

WEIGHTS = {
    "on_time_delivery": 0.35,
    "order_completion": 0.25,
    "quality_acceptance": 0.30,
    "delay_penalty": 0.10,
}

MINIMUM_DELIVERIES_FOR_RELIABLE_SCORE = 2


def compute_supplier_scorecard(supplier) -> dict:
    deliveries = list(supplier.deliveries.all())
    total_deliveries = len(deliveries)

    total_pos = 0
    completed_pos = 0
    if hasattr(supplier, "purchase_orders"):
        pos = list(supplier.purchase_orders.exclude(status="cancelled"))
        total_pos = len(pos)
        completed_pos = sum(1 for p in pos if p.status == "received")

    base = {
        "supplier_id": str(supplier.id),
        "supplier_code": supplier.supplier_code,
        "supplier_name": supplier.name,
        "city": supplier.city,
        "state": supplier.state,
        "is_demo_supplier": supplier.is_demo_supplier,
        "calculated_at": timezone.now().isoformat(),
        "formula_weights": WEIGHTS,
        "total_purchase_orders": total_pos,
        "completed_purchase_orders": completed_pos,
        "total_deliveries_recorded": total_deliveries,
    }

    if total_deliveries == 0:
        return {
            **base,
            "data_sufficiency": "insufficient_data",
            "status_note": "No historical delivery records exist yet. Record supplier deliveries to compute a reliability score.",
            "on_time_delivery_pct": None,
            "order_completion_pct": None,
            "average_delay_days": None,
            "quality_acceptance_pct": None,
            "rejection_pct": None,
            "overall_reliability_score": None,
            "rating_band": "Unrated",
        }

    on_time_count = sum(1 for d in deliveries if d.delay_days <= 0)
    on_time_pct = (on_time_count / total_deliveries) * 100.0

    total_ordered = sum(d.ordered_quantity for d in deliveries)
    total_received = sum(d.received_quantity for d in deliveries)
    total_accepted = sum(d.accepted_quantity for d in deliveries)
    total_rejected = sum(d.rejected_quantity for d in deliveries)

    completion_pct = (total_received / total_ordered * 100.0) if total_ordered > 0 else 100.0
    completion_pct = min(completion_pct, 100.0)

    quality_pct = (total_accepted / total_received * 100.0) if total_received > 0 else 0.0
    rejection_pct = (total_rejected / total_received * 100.0) if total_received > 0 else 0.0
    avg_delay = sum(d.delay_days for d in deliveries) / total_deliveries

    # Convert average delay into a 0-100 timeliness score (each average delay day deducts 10 pts, floored at 0)
    delay_score = max(0.0, 100.0 - (avg_delay * 10.0))

    overall = (
        on_time_pct * WEIGHTS["on_time_delivery"]
        + completion_pct * WEIGHTS["order_completion"]
        + quality_pct * WEIGHTS["quality_acceptance"]
        + delay_score * WEIGHTS["delay_penalty"]
    )
    overall = round(min(max(overall, 0.0), 100.0), 1)

    if overall >= 85:
        band = "Excellent"
    elif overall >= 70:
        band = "Reliable"
    elif overall >= 50:
        band = "Watchlist"
    else:
        band = "At Risk"

    sufficiency = "sufficient" if total_deliveries >= MINIMUM_DELIVERIES_FOR_RELIABLE_SCORE else "limited_data"
    note = (
        f"Score computed from {total_deliveries} historical delivery record(s) using weighted formula."
        if sufficiency == "sufficient"
        else f"Limited sample ({total_deliveries} delivery record). Interpret with caution until more deliveries are recorded."
    )

    return {
        **base,
        "data_sufficiency": sufficiency,
        "status_note": note,
        "on_time_delivery_pct": round(on_time_pct, 1),
        "order_completion_pct": round(completion_pct, 1),
        "average_delay_days": round(avg_delay, 2),
        "quality_acceptance_pct": round(quality_pct, 1),
        "rejection_pct": round(rejection_pct, 1),
        "overall_reliability_score": overall,
        "rating_band": band,
    }
