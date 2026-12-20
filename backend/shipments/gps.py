"""GPS provider abstraction & coordinate validation for real and simulated shipment tracking."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.utils import timezone
from rest_framework.exceptions import ValidationError


@dataclass
class GPSFix:
    latitude: Decimal
    longitude: Decimal
    speed_kmh: Decimal | None = None
    heading: Decimal | None = None
    accuracy_m: Decimal | None = None
    location_name: str = ""
    source: str = "gps_device"
    recorded_at: datetime | None = None


def validate_coordinates(lat, lng) -> tuple[Decimal, Decimal]:
    try:
        lat_d = Decimal(str(lat)).quantize(Decimal("0.000001"))
        lng_d = Decimal(str(lng)).quantize(Decimal("0.000001"))
    except (InvalidOperation, ValueError, TypeError):
        raise ValidationError("Latitude and longitude must be valid decimal numbers.")
    if not (Decimal("-90") <= lat_d <= Decimal("90")):
        raise ValidationError("Latitude must be between -90 and 90 degrees.")
    if not (Decimal("-180") <= lng_d <= Decimal("180")):
        raise ValidationError("Longitude must be between -180 and 180 degrees.")
    return lat_d, lng_d


def is_within_india_bounds(lat: Decimal, lng: Decimal) -> bool:
    return (Decimal("6.0") <= lat <= Decimal("38.0")) and (Decimal("68.0") <= lng <= Decimal("98.0"))


def is_timestamp_stale(last_location_at: datetime | None) -> bool:
    if last_location_at is None:
        return True
    threshold_minutes = getattr(settings, "GPS_STALE_MINUTES", 15)
    age_seconds = (timezone.now() - last_location_at).total_seconds()
    return age_seconds > (threshold_minutes * 60)


class GPSProviderBase:
    """Interface for plugging in Android apps, vehicle telematics devices, or third-party GPS APIs."""

    name: str = "base"

    def normalize_fix(self, payload: dict) -> GPSFix:
        raise NotImplementedError


class DirectWebhookGPSProvider(GPSProviderBase):
    """Accepts normalized JSON fixes from an authenticated Android driver app or GPS tracker webhook."""

    name = "direct_webhook"

    def normalize_fix(self, payload: dict) -> GPSFix:
        lat, lng = validate_coordinates(payload.get("latitude"), payload.get("longitude"))
        speed = Decimal(str(payload["speed_kmh"])).quantize(Decimal("0.01")) if payload.get("speed_kmh") not in (None, "") else None
        heading = Decimal(str(payload["heading"])).quantize(Decimal("0.01")) if payload.get("heading") not in (None, "") else None
        acc = Decimal(str(payload["accuracy_m"])).quantize(Decimal("0.01")) if payload.get("accuracy_m") not in (None, "") else None
        source = payload.get("source", "gps_device")
        if source not in {"gps_device", "android_app", "provider_api", "simulated"}:
            raise ValidationError("Invalid GPS source identifier.")
        return GPSFix(
            latitude=lat,
            longitude=lng,
            speed_kmh=speed,
            heading=heading,
            accuracy_m=acc,
            location_name=str(payload.get("location_name", ""))[:160],
            source=source,
            recorded_at=payload.get("recorded_at") or timezone.now(),
        )


def get_gps_provider() -> GPSProviderBase:
    return DirectWebhookGPSProvider()
