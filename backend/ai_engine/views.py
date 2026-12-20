from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from inventory.models import Inventory
from shipments.models import Shipment
from users.constants import STAFF_ROLE_CODES
from warehouses.models import Warehouse

from .delay_predictor import predict_shipment_delay
from .forecasting import forecast_product_demand
from .models import PredictionLog
from .routing_service import optimize_delivery_route
from .supplier_insights import generate_supplier_insights


class IsStaffAI(permissions.BasePermission):
    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated and request.user.has_any_role(STAFF_ROLE_CODES))


class InventoryForecastView(APIView):
    permission_classes = [IsStaffAI]

    @extend_schema(tags=["AI Engine"], summary="Get AI inventory demand forecast & reorder recommendations", responses={200: OpenApiTypes.OBJECT})
    def get(self, request):
        product_id = request.query_params.get("product")
        horizon = int(request.query_params.get("horizon_days", 14))
        return Response(forecast_product_demand(product_id=product_id, horizon_days=horizon))

    @extend_schema(tags=["AI Engine"], summary="Run & log AI inventory demand forecast", request=OpenApiTypes.OBJECT, responses={200: OpenApiTypes.OBJECT})
    def post(self, request):
        product_id = request.data.get("product")
        horizon = int(request.data.get("horizon_days", 14))
        data = forecast_product_demand(product_id=product_id, horizon_days=horizon)
        PredictionLog.objects.create(
            task_type=PredictionLog.TaskType.INVENTORY_FORECAST,
            model_version=data[0]["model_version"] if data else "none",
            data_sufficiency=data[0]["data_sufficiency"] if data else "insufficient_data",
            reference_id=str(product_id or "all"),
            input_summary={"horizon_days": horizon, "product_count": len(data)},
            output_payload={"items_at_risk": sum(1 for r in data if r["shortage_risk"] in {"critical", "high"})},
            requested_by=request.user,
        )
        return Response(data)


class DelayPredictionView(APIView):
    permission_classes = [IsStaffAI]

    @extend_schema(tags=["AI Engine"], summary="Predict shipment delay risk", request=OpenApiTypes.OBJECT, responses={200: dict})
    def post(self, request):
        shipment_id = request.data.get("shipment_id")
        shipment = Shipment.objects.select_related("origin_warehouse").filter(id=shipment_id).first()
        if not shipment:
            return Response(
                {"error": {"code": "not_found", "message": "Shipment not found.", "details": None}},
                status=status.HTTP_404_NOT_FOUND,
            )
        result = predict_shipment_delay(shipment)
        PredictionLog.objects.create(
            task_type=PredictionLog.TaskType.DELAY_PREDICTION,
            model_version=result["model_version"],
            data_sufficiency=result["data_sufficiency"],
            reference_id=shipment.tracking_id,
            input_summary={"shipment_id": str(shipment.id)},
            output_payload=result,
            requested_by=request.user,
        )
        return Response(result)


class DelayPredictionListView(APIView):
    permission_classes = [IsStaffAI]

    @extend_schema(tags=["AI Engine"], summary="Evaluate delay risk for active shipments", responses={200: OpenApiTypes.OBJECT})
    def get(self, request):
        active = Shipment.objects.select_related("origin_warehouse").exclude(
            status__in=["delivered", "cancelled"]
        )[:25]
        return Response([predict_shipment_delay(s) for s in active])


class RouteOptimizationView(APIView):
    permission_classes = [IsStaffAI]

    @extend_schema(tags=["AI Engine"], summary="Optimize multi-stop Indian delivery route via OSRM or Haversine fallback", request=OpenApiTypes.OBJECT, responses={200: dict})
    def post(self, request):
        origin = request.data.get("origin")
        stops = request.data.get("stops", [])
        if not origin or "lat" not in origin or "lng" not in origin:
            return Response(
                {"error": {"code": "invalid_origin", "message": "Origin with lat & lng is required.", "details": None}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = optimize_delivery_route(origin, stops)
        PredictionLog.objects.create(
            task_type=PredictionLog.TaskType.ROUTE_OPTIMIZATION,
            model_version=result["source"],
            data_sufficiency="sufficient" if result["source"] == "osrm_routing_estimate" else "limited_data",
            reference_id=str(origin.get("label", "custom")),
            input_summary={"stops_count": len(stops)},
            output_payload={
                "total_distance_km": result["total_distance_km"],
                "distance_saved_km": result["distance_saved_km"],
            },
            requested_by=request.user,
        )
        return Response(result)


class SupplierInsightsView(APIView):
    permission_classes = [IsStaffAI]

    @extend_schema(tags=["AI Engine"], summary="Generate explainable supplier risk & performance insights", responses={200: OpenApiTypes.OBJECT})
    def get(self, request):
        return Response(generate_supplier_insights())


class ControlTowerView(APIView):
    """Unified NEXUS AI Control Tower combining live alerts and explainable recommendations."""

    permission_classes = [IsStaffAI]

    @extend_schema(tags=["AI Engine"], summary="Unified AI Control Tower operational intelligence feed", responses={200: dict})
    def get(self, request):
        now = timezone.now().isoformat()
        shipments_qs = Shipment.objects.select_related("origin_warehouse")
        delayed_shipments = list(shipments_qs.filter(status__in=["delayed", "failed"])[:10])
        active_shipments = shipments_qs.exclude(status__in=["delivered", "cancelled"]).count()

        low_stock_items = [
            i
            for i in Inventory.objects.select_related("product", "warehouse").filter(product__product_type="raw_material")
            if i.stock_status in {"out_of_stock", "critical", "low_stock"}
        ]
        forecasts = forecast_product_demand(horizon_days=14)
        at_risk_forecasts = [f for f in forecasts if f["shortage_risk"] in {"critical", "high"}]

        supplier_warnings = [w for w in generate_supplier_insights() if w["severity"] in {"high", "medium"}]

        capacity_warnings = []
        for wh in Warehouse.objects.prefetch_related("inventory_items").filter(is_active=True):
            util = wh.get_utilization_pct()
            if util is not None and util >= 80:
                capacity_warnings.append(
                    {
                        "warehouse_id": str(wh.id),
                        "code": wh.code,
                        "name": wh.name,
                        "city": wh.city,
                        "utilization_pct": util,
                    }
                )

        recommendations = []
        for sh in delayed_shipments:
            recommendations.append(
                {
                    "id": f"sh-{sh.id}",
                    "severity": "high",
                    "module": "shipments",
                    "link": "/shipments",
                    "kind": "recommendation",
                    "title": f"Delayed shipment {sh.tracking_id} ({sh.origin_warehouse.city} → {sh.city})",
                    "explanation": sh.delay_reason or "Marked delayed without specific carrier reason.",
                    "suggested_action": "Contact assigned driver, update customer ETA, or reroute from nearest hub.",
                    "timestamp": now,
                }
            )
        for f in at_risk_forecasts[:6]:
            recommendations.append(
                {
                    "id": f"inv-{f['product_id']}",
                    "severity": "high" if f["shortage_risk"] == "critical" else "medium",
                    "module": "inventory",
                    "link": "/inventory",
                    "kind": "recommendation",
                    "title": f"Shortage risk: {f['product_sku']} ({f['product_name']})",
                    "explanation": f["explanation"],
                    "suggested_action": f"Create Purchase Order for ~{f['suggested_reorder_qty']} units.",
                    "timestamp": now,
                }
            )
        for w in supplier_warnings[:5]:
            recommendations.append(
                {
                    "id": f"sup-{w['supplier_id']}-{w['type']}",
                    "severity": w["severity"],
                    "module": "suppliers",
                    "link": "/suppliers",
                    "kind": "recommendation",
                    "title": w["title"],
                    "explanation": w["explanation"],
                    "suggested_action": w["recommended_action"],
                    "timestamp": now,
                }
            )

        status_label = "critical" if (delayed_shipments or any(r["shortage_risk"] == "critical" for r in at_risk_forecasts)) else (
            "watch" if (low_stock_items or supplier_warnings or capacity_warnings) else "healthy"
        )

        return Response(
            {
                "overall_status": status_label,
                "generated_at": now,
                "summary": {
                    "active_shipments": active_shipments,
                    "delayed_or_failed_shipments": len(delayed_shipments),
                    "low_stock_skus": len(low_stock_items),
                    "at_risk_forecasts": len(at_risk_forecasts),
                    "supplier_warnings": len(supplier_warnings),
                    "warehouse_capacity_warnings": len(capacity_warnings),
                },
                "capacity_warnings": capacity_warnings,
                "recommendations": recommendations,
            }
        )
