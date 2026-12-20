import csv
from decimal import Decimal
import io

from django.db.models import Avg, Count, Sum
from django.db.models.functions import TruncDate
from django.http import HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from config.localization import format_date_ist, format_inr
from customers.models import CustomerProfile
from inventory.models import Inventory
from orders.models import Order
from procurement.models import PurchaseOrder
from shipments.models import Shipment
from suppliers.models import Supplier
from suppliers.scorecard import compute_supplier_scorecard
from users.constants import STAFF_ROLE_CODES
from warehouses.models import Warehouse


class IsAnalyticsStaff(permissions.BasePermission):
    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated and request.user.has_any_role(STAFF_ROLE_CODES))


class AnalyticsOverviewView(APIView):
    permission_classes = [IsAnalyticsStaff]

    @extend_schema(tags=["Analytics"], summary="Executive supply chain analytics overview (INR, real DB)", responses={200: dict})
    def get(self, request):
        orders = Order.objects.all()
        valid_orders = orders.exclude(status="cancelled")
        revenue = valid_orders.aggregate(total=Sum("total_inr"))["total"] or Decimal("0.00")
        order_count = orders.count()
        avg_order = (revenue / valid_orders.count()) if valid_orders.exists() else Decimal("0.00")

        shipments = Shipment.objects.all()
        sh_total = shipments.count()
        sh_delivered = shipments.filter(status="delivered").count()
        sh_delayed = shipments.filter(status="delayed").count()
        sh_active = shipments.exclude(status__in=["delivered", "cancelled", "failed"]).count()

        inv_qs = Inventory.objects.select_related("product", "warehouse").filter(
            product__product_type="raw_material"
        )
        inv_value = sum((i.current_stock * i.product.cost_price_inr for i in inv_qs), Decimal("0.00"))
        low_stock_count = sum(1 for i in inv_qs if i.stock_status in {"out_of_stock", "critical", "low_stock"})

        suppliers = list(Supplier.objects.filter(is_active=True).prefetch_related("deliveries"))
        scores = [
            compute_supplier_scorecard(s)["overall_reliability_score"]
            for s in suppliers
        ]
        valid_scores = [s for s in scores if s is not None]
        avg_supplier_score = round(sum(valid_scores) / len(valid_scores), 1) if valid_scores else None

        po_spend = (
            PurchaseOrder.objects.exclude(status="cancelled").aggregate(total=Sum("total_inr"))["total"]
            or Decimal("0.00")
        )

        return Response(
            {
                "currency": "INR",
                "orders": {
                    "total": order_count,
                    "active": valid_orders.exclude(status="delivered").count(),
                    "revenue_inr": f"{revenue:.2f}",
                    "revenue_display": format_inr(revenue),
                    "avg_order_value_inr": f"{avg_order:.2f}",
                    "avg_order_value_display": format_inr(avg_order),
                },
                "shipments": {
                    "total": sh_total,
                    "active": sh_active,
                    "delivered": sh_delivered,
                    "delayed": sh_delayed,
                    "failed": shipments.filter(status="failed").count(),
                    "success_rate_pct": round((sh_delivered / sh_total) * 100, 1) if sh_total else None,
                },
                "inventory": {
                    "sku_warehouse_records": inv_qs.count(),
                    "total_units": sum(i.current_stock for i in inv_qs),
                    "low_stock_count": low_stock_count,
                    "valuation_inr": f"{inv_value:.2f}",
                    "valuation_display": format_inr(inv_value),
                },
                "suppliers": {
                    "active_count": len(suppliers),
                    "avg_reliability_score": avg_supplier_score,
                    "procurement_spend_inr": f"{po_spend:.2f}",
                    "procurement_spend_display": format_inr(po_spend),
                },
                "warehouses": {
                    "active_count": Warehouse.objects.filter(is_active=True).count(),
                },
                "customers": {
                    "total": CustomerProfile.objects.count(),
                },
            }
        )


class OrderAnalyticsView(APIView):
    permission_classes = [IsAnalyticsStaff]

    @extend_schema(tags=["Analytics"], summary="Order status breakdown and daily revenue trends (INR)", responses={200: dict})
    def get(self, request):
        by_status = list(Order.objects.values("status").annotate(count=Count("id")).order_by("-count"))
        daily = [
            {
                "date": format_date_ist(row["day"]),
                "orders": row["count"],
                "revenue_inr": float(row["revenue"] or 0),
            }
            for row in (
                Order.objects.exclude(status="cancelled")
                .annotate(day=TruncDate("order_date"))
                .values("day")
                .annotate(count=Count("id"), revenue=Sum("total_inr"))
                .order_by("day")
            )
        ]
        return Response({"by_status": by_status, "daily_trends": daily})


class ShipmentAnalyticsView(APIView):
    permission_classes = [IsAnalyticsStaff]

    @extend_schema(tags=["Analytics"], summary="Shipment status & route distance metrics", responses={200: dict})
    def get(self, request):
        by_status = list(Shipment.objects.values("status").annotate(count=Count("id")).order_by("-count"))
        avg_dist = Shipment.objects.aggregate(avg=Avg("estimated_distance_km"))["avg"]
        by_city = list(Shipment.objects.values("city", "state").annotate(count=Count("id")).order_by("-count")[:10])
        return Response(
            {
                "by_status": by_status,
                "average_distance_km": round(float(avg_dist), 1) if avg_dist is not None else None,
                "top_destinations": by_city,
            }
        )


class InventoryAnalyticsView(APIView):
    permission_classes = [IsAnalyticsStaff]

    @extend_schema(tags=["Analytics"], summary="Inventory health distribution across warehouses", responses={200: dict})
    def get(self, request):
        inv = list(
            Inventory.objects.select_related("product", "warehouse").filter(
                product__product_type="raw_material"
            )
        )
        status_counts: dict[str, int] = {}
        by_wh: dict[str, dict] = {}
        for item in inv:
            st = item.stock_status
            status_counts[st] = status_counts.get(st, 0) + 1
            wh_key = item.warehouse.code
            bucket = by_wh.setdefault(
                wh_key,
                {"warehouse": wh_key, "city": item.warehouse.city, "units": 0, "valuation_inr": 0.0},
            )
            bucket["units"] += item.current_stock
            bucket["valuation_inr"] = round(
                bucket["valuation_inr"] + float(item.current_stock * item.product.cost_price_inr), 2
            )
        return Response({"status_breakdown": status_counts, "by_warehouse": list(by_wh.values())})


class SupplierAnalyticsView(APIView):
    permission_classes = [IsAnalyticsStaff]

    @extend_schema(tags=["Analytics"], summary="Supplier scorecard comparison analytics", responses={200: OpenApiTypes.OBJECT})
    def get(self, request):
        suppliers = Supplier.objects.filter(is_active=True).prefetch_related("deliveries", "purchase_orders")
        return Response([compute_supplier_scorecard(s) for s in suppliers])


class WarehouseAnalyticsView(APIView):
    permission_classes = [IsAnalyticsStaff]

    @extend_schema(tags=["Analytics"], summary="Warehouse capacity and utilization analytics", responses={200: OpenApiTypes.OBJECT})
    def get(self, request):
        data = []
        for wh in Warehouse.objects.prefetch_related("inventory_items").filter(is_active=True):
            data.append(
                {
                    "code": wh.code,
                    "name": wh.name,
                    "city": wh.city,
                    "state": wh.state,
                    "total_capacity": wh.total_capacity_units,
                    "used_capacity": wh.get_used_units(),
                    "utilization_pct": wh.get_utilization_pct(),
                }
            )
        return Response(data)


class LogisticsAnalyticsView(APIView):
    permission_classes = [IsAnalyticsStaff]

    @extend_schema(tags=["Analytics"], summary="Logistics workload and delivery distance summary", responses={200: dict})
    def get(self, request):
        by_assignee = list(
            Shipment.objects.exclude(assigned_to__isnull=True)
            .values("assigned_to__full_name")
            .annotate(total=Count("id"))
            .order_by("-total")
        )
        total_km = Shipment.objects.aggregate(s=Sum("estimated_distance_km"))["s"] or 0
        return Response({"total_estimated_km": round(float(total_km), 1), "workload_by_employee": by_assignee})


class ExportReportView(APIView):
    """Export real database reports in CSV or ReportLab PDF format."""

    permission_classes = [IsAnalyticsStaff]

    def perform_content_negotiation(self, request, force=False):
        # Allow ?format=csv and ?format=pdf query parameters without DRF renderer 404
        return (None, None)

    @extend_schema(tags=["Analytics"], summary="Export orders, shipments, inventory, suppliers, or purchase-orders report (CSV/PDF)", responses={200: OpenApiTypes.BINARY})
    def get(self, request, report_type: str):
        fmt = (request.query_params.get("format") or request.query_params.get("export") or "csv").lower()
        title, headers, rows = self._build_rows(report_type)
        if not headers:
            return Response(
                {"error": {"code": "invalid_report", "message": "Unknown report type.", "details": None}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if fmt == "pdf":
            return self._render_pdf(title, headers, rows, report_type)
        return self._render_csv(headers, rows, report_type)

    def _build_rows(self, report_type: str):
        if report_type == "orders":
            rows = [
                [
                    o.order_number,
                    o.customer.user.full_name,
                    f"{o.city}, {o.state}",
                    o.status,
                    format_date_ist(o.order_date),
                    f"INR {o.total_inr:.2f}",
                ]
                for o in Order.objects.select_related("customer__user")[:500]
            ]
            return "NEXUS Orders Report (INR)", ["Order #", "Customer", "Destination", "Status", "Order Date (IST)", "Total (INR)"], rows

        if report_type == "shipments":
            rows = [
                [
                    s.tracking_id,
                    s.origin_warehouse.city,
                    f"{s.city}, {s.state}",
                    s.status,
                    s.priority,
                    f"{s.estimated_distance_km or '-'} km",
                    format_date_ist(s.expected_delivery_date),
                    "Simulated" if s.is_simulated_tracking else "Live GPS",
                ]
                for s in Shipment.objects.select_related("origin_warehouse")[:500]
            ]
            return "NEXUS Shipments Report", ["Tracking ID", "Origin", "Destination", "Status", "Priority", "Est. Distance", "ETA (IST)", "Mode"], rows

        if report_type == "inventory":
            rows = [
                [
                    i.product.sku,
                    i.product.name,
                    i.warehouse.code,
                    str(i.current_stock),
                    str(i.reserved_stock),
                    str(i.available_stock),
                    str(i.reorder_level),
                    i.stock_status,
                ]
                for i in Inventory.objects.select_related("product", "warehouse").filter(product__product_type="raw_material")[:500]
            ]
            return "NEXUS Raw Materials & Inputs Inventory Report", ["SKU", "Raw Material / Input", "Warehouse", "Current", "Reserved", "Available", "Reorder Lvl", "Status"], rows

        if report_type == "suppliers":
            rows = []
            for sup in Supplier.objects.prefetch_related("deliveries"):
                sc = compute_supplier_scorecard(sup)
                rows.append([
                    sup.supplier_code,
                    sup.name,
                    f"{sup.city}, {sup.state}",
                    str(sc["total_deliveries_recorded"]),
                    f"{sc['on_time_delivery_pct']}%" if sc["on_time_delivery_pct"] is not None else "N/A",
                    f"{sc['quality_acceptance_pct']}%" if sc["quality_acceptance_pct"] is not None else "N/A",
                    str(sc["overall_reliability_score"]) if sc["overall_reliability_score"] is not None else "Unrated",
                    sc["rating_band"],
                ])
            return "NEXUS Supplier Scorecard Report", ["Code", "Supplier", "Location", "Deliveries", "On-Time", "Quality", "Score", "Band"], rows

        if report_type == "purchase-orders":
            rows = [
                [
                    p.po_number,
                    p.supplier.name,
                    p.destination_warehouse.code,
                    p.status,
                    format_date_ist(p.expected_delivery_date),
                    f"INR {p.total_inr:.2f}",
                ]
                for p in PurchaseOrder.objects.select_related("supplier", "destination_warehouse")[:500]
            ]
            return "NEXUS Procurement Report (INR)", ["PO #", "Supplier", "Warehouse", "Status", "Expected (IST)", "Total (INR)"], rows

        return "", [], []

    def _render_csv(self, headers, rows, report_type: str) -> HttpResponse:
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(headers)
        writer.writerows(rows)
        resp = HttpResponse(buf.getvalue(), content_type="text/csv; charset=utf-8")
        resp["Content-Disposition"] = f'attachment; filename="nexus-{report_type}-report.csv"'
        return resp

    def _render_pdf(self, title: str, headers, rows, report_type: str) -> HttpResponse:
        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=landscape(A4), topMargin=30, bottomMargin=30)
        styles = getSampleStyleSheet()
        elements = [
            Paragraph(title, styles["Title"]),
            Paragraph("NEXUS — Intelligent Supply Chain Management Platform (India · IST · INR)", styles["Normal"]),
            Spacer(1, 14),
        ]
        table_data = [headers] + (rows if rows else [["No records available"] + [""] * (len(headers) - 1)])
        table = Table(table_data, repeatRows=1)
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#172554")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        elements.append(table)
        doc.build(elements)
        resp = HttpResponse(buf.getvalue(), content_type="application/pdf")
        resp["Content-Disposition"] = f'attachment; filename="nexus-{report_type}-report.pdf"'
        return resp
