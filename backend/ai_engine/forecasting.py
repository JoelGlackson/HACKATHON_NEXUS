"""AI inventory demand forecasting using Pandas, NumPy, and Scikit-learn with honest sufficiency checks."""
from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from django.conf import settings
from django.db.models import Sum
from django.db.models.functions import TruncDate
from django.utils import timezone
from sklearn.linear_model import LinearRegression

from inventory.models import Inventory, InventoryTransaction

MODEL_DIR = Path(settings.PROJECT_ROOT) / "ml_models" / "inventory_prediction"


def forecast_product_demand(product_id=None, horizon_days: int = 14) -> list[dict]:
    horizon_days = max(7, min(int(horizon_days or 14), 90))
    inventories = Inventory.objects.select_related("product", "warehouse").filter(
        product__product_type="raw_material"
    )
    if product_id:
        inventories = inventories.filter(product_id=product_id)

    # Aggregate stock by product across warehouses
    product_map: dict[str, dict] = {}
    for inv in inventories:
        pid = str(inv.product_id)
        bucket = product_map.setdefault(
            pid,
            {
                "product": inv.product,
                "current_stock": 0,
                "reserved_stock": 0,
                "available_stock": 0,
                "reorder_level": 0,
                "minimum_stock": 0,
            },
        )
        bucket["current_stock"] += inv.current_stock
        bucket["reserved_stock"] += inv.reserved_stock
        bucket["available_stock"] += inv.available_stock
        bucket["reorder_level"] += inv.reorder_level
        bucket["minimum_stock"] += inv.minimum_stock

    results = []
    for pid, info in product_map.items():
        product = info["product"]
        rows = list(
            InventoryTransaction.objects.filter(
                product=product,
                transaction_type__in=["stock_out", "damaged"],
            )
            .annotate(day=TruncDate("created_at"))
            .values("day")
            .annotate(qty=Sum("quantity"))
            .order_by("day")
        )
        # Convert negative outbound transaction totals to positive consumption magnitudes
        rows = [{"day": r["day"], "qty": abs(int(r["qty"] or 0))} for r in rows if r["qty"]]
        n_days = len(rows)
        avail = info["available_stock"]
        reorder_lvl = info["reorder_level"]

        if n_days == 0:
            results.append(
                {
                    "product_id": pid,
                    "product_sku": product.sku,
                    "product_name": product.name,
                    "available_stock": avail,
                    "reorder_level": reorder_lvl,
                    "horizon_days": horizon_days,
                    "data_points": 0,
                    "data_sufficiency": "insufficient_data",
                    "model_version": "none-insufficient-history",
                    "daily_avg_demand": None,
                    "expected_demand": None,
                    "projected_stock_end": avail,
                    "shortage_risk": "low" if avail > reorder_lvl else "medium",
                    "suggested_reorder_qty": max(reorder_lvl * 2 - avail, 0) if avail <= reorder_lvl else 0,
                    "suggested_reorder_days": 0 if avail <= reorder_lvl else None,
                    "r2_score": None,
                    "explanation": "Insufficient historical order data to train a forecast model. Showing reorder-threshold check only.",
                }
            )
            continue

        df = pd.DataFrame(rows)
        df["day"] = pd.to_datetime(df["day"])
        df = df.sort_values("day")
        df["t"] = (df["day"] - df["day"].min()).dt.days
        total_span = max(int(df["t"].max()) + 1, 1)
        avg_daily = float(df["qty"].sum()) / max(total_span, 1)

        if n_days >= 5:
            X = df[["t"]].to_numpy(dtype=float)
            y = df["qty"].to_numpy(dtype=float)
            model = LinearRegression()
            model.fit(X, y)
            r2 = round(float(model.score(X, y)), 3) if n_days >= 6 and np.std(y) > 0 else None
            last_t = int(df["t"].max())
            future_t = np.arange(last_t + 1, last_t + 1 + horizon_days).reshape(-1, 1)
            preds = np.clip(model.predict(future_t), 0.0, None)
            expected_demand = round(float(preds.sum()), 1)
            daily_rate = round(float(preds.mean()), 2)
            sufficiency = "sufficient" if n_days >= 10 else "limited_data"
            model_ver = "sklearn-linear-reg-v1"
            try:
                MODEL_DIR.mkdir(parents=True, exist_ok=True)
                joblib.dump(model, MODEL_DIR / f"demand_{product.sku}.joblib")
            except Exception:
                pass
            explanation = (
                f"Linear trend forecast fitted on {n_days} historical demand day(s) "
                f"(avg {daily_rate}/day over next {horizon_days} days)."
                + (" Interpret with caution due to limited sample size." if sufficiency == "limited_data" else "")
            )
        else:
            daily_rate = round(avg_daily, 2)
            expected_demand = round(daily_rate * horizon_days, 1)
            r2 = None
            sufficiency = "limited_data"
            model_ver = "baseline-daily-avg-v1"
            explanation = (
                f"Transparent moving baseline using {n_days} order day(s) "
                f"(need >= 5 days for Scikit-learn trend regression)."
            )

        projected_end = round(avail - expected_demand, 1)
        if projected_end <= 0:
            risk = "critical"
        elif projected_end <= info["minimum_stock"]:
            risk = "high"
        elif projected_end <= reorder_lvl:
            risk = "medium"
        else:
            risk = "low"

        target_stock = expected_demand + reorder_lvl
        reorder_qty = int(np.ceil(max(target_stock - avail, 0))) if risk in {"critical", "high", "medium"} else 0
        days_to_stockout = int(avail / daily_rate) if daily_rate > 0 else None

        results.append(
            {
                "product_id": pid,
                "product_sku": product.sku,
                "product_name": product.name,
                "available_stock": avail,
                "reorder_level": reorder_lvl,
                "horizon_days": horizon_days,
                "data_points": n_days,
                "data_sufficiency": sufficiency,
                "model_version": model_ver,
                "daily_avg_demand": daily_rate,
                "expected_demand": expected_demand,
                "projected_stock_end": projected_end,
                "shortage_risk": risk,
                "suggested_reorder_qty": reorder_qty,
                "suggested_reorder_days": days_to_stockout,
                "r2_score": r2,
                "explanation": explanation,
                "generated_at": timezone.now().isoformat(),
            }
        )

    risk_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    results.sort(key=lambda r: (risk_order.get(r["shortage_risk"], 4), -(r["suggested_reorder_qty"] or 0)))
    return results
