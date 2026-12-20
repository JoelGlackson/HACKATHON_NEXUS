"""PredictionLog model recording model versions, sufficiency labels, and historical predictions."""
import uuid

from django.conf import settings
from django.db import models


class PredictionLog(models.Model):
    class TaskType(models.TextChoices):
        INVENTORY_FORECAST = "inventory_forecast", "Inventory Demand Forecast"
        DELAY_PREDICTION = "delay_prediction", "Shipment Delay Prediction"
        ROUTE_OPTIMIZATION = "route_optimization", "Route Optimization"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    task_type = models.CharField(max_length=32, choices=TaskType.choices, db_index=True)
    model_version = models.CharField(max_length=64, default="baseline-v1")
    data_sufficiency = models.CharField(max_length=24, default="limited_data")
    reference_id = models.CharField(max_length=64, blank=True, default="", db_index=True)
    input_summary = models.JSONField(default=dict, blank=True)
    output_payload = models.JSONField(default=dict, blank=True)
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
