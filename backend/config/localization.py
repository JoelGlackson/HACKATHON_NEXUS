"""India localization helpers: +91 phone validation, PIN codes, INR formatting, IST dates, and Indian city coordinates."""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal, InvalidOperation
import re
from zoneinfo import ZoneInfo

from django.core.exceptions import ValidationError

IST = ZoneInfo("Asia/Kolkata")
INDIAN_MOBILE_REGEX = re.compile(r"^\+91[6-9]\d{9}$")
INDIAN_PIN_REGEX = re.compile(r"^[1-9]\d{5}$")

INDIAN_CITIES: dict[str, dict[str, float | str]] = {
    "Bengaluru": {"state": "Karnataka", "district": "Bengaluru Urban", "lat": 12.9716, "lng": 77.5946},
    "Mysuru": {"state": "Karnataka", "district": "Mysuru", "lat": 12.2958, "lng": 76.6394},
    "Mangaluru": {"state": "Karnataka", "district": "Dakshina Kannada", "lat": 12.9141, "lng": 74.8560},
    "Hubballi": {"state": "Karnataka", "district": "Dharwad", "lat": 15.3647, "lng": 75.1240},
    "Belagavi": {"state": "Karnataka", "district": "Belagavi", "lat": 15.8497, "lng": 74.4977},
    "Tumakuru": {"state": "Karnataka", "district": "Tumakuru", "lat": 13.3379, "lng": 77.1173},
    "Chennai": {"state": "Tamil Nadu", "district": "Chennai", "lat": 13.0827, "lng": 80.2707},
    "Coimbatore": {"state": "Tamil Nadu", "district": "Coimbatore", "lat": 11.0168, "lng": 76.9558},
    "Madurai": {"state": "Tamil Nadu", "district": "Madurai", "lat": 9.9252, "lng": 78.1198},
    "Salem": {"state": "Tamil Nadu", "district": "Salem", "lat": 11.6643, "lng": 78.1460},
    "Kochi": {"state": "Kerala", "district": "Ernakulam", "lat": 9.9312, "lng": 76.2673},
    "Thiruvananthapuram": {"state": "Kerala", "district": "Thiruvananthapuram", "lat": 8.5241, "lng": 76.9366},
    "Kozhikode": {"state": "Kerala", "district": "Kozhikode", "lat": 11.2588, "lng": 75.7804},
    "Mumbai": {"state": "Maharashtra", "district": "Mumbai Suburban", "lat": 19.0760, "lng": 72.8777},
    "Pune": {"state": "Maharashtra", "district": "Pune", "lat": 18.5204, "lng": 73.8567},
    "Nagpur": {"state": "Maharashtra", "district": "Nagpur", "lat": 21.1458, "lng": 79.0882},
    "Hyderabad": {"state": "Telangana", "district": "Hyderabad", "lat": 17.3850, "lng": 78.4867},
    "Warangal": {"state": "Telangana", "district": "Warangal", "lat": 17.9689, "lng": 79.5941},
}

INDIAN_STATES = sorted({str(meta["state"]) for meta in INDIAN_CITIES.values()} | {
    "Andhra Pradesh",
    "Delhi",
    "Goa",
    "Gujarat",
    "Madhya Pradesh",
    "Rajasthan",
    "Uttar Pradesh",
    "West Bengal",
})


def normalize_indian_phone(value: str | None) -> str:
    """Normalize input phone number to E.164 (+91XXXXXXXXXX) and validate 10-digit Indian mobile rules."""
    if value is None:
        return ""
    raw = str(value).strip()
    if not raw:
        return ""
    digits = re.sub(r"\D", "", raw)
    if digits.startswith("91") and len(digits) == 12:
        normalized = f"+{digits}"
    elif digits.startswith("0") and len(digits) == 11:
        normalized = f"+91{digits[1:]}"
    elif len(digits) == 10:
        normalized = f"+91{digits}"
    else:
        raise ValidationError("Enter a valid 10-digit Indian mobile number (+91).")

    if not INDIAN_MOBILE_REGEX.match(normalized):
        raise ValidationError("Indian mobile numbers must start with 6, 7, 8, or 9 and contain exactly 10 digits.")
    return normalized


def validate_indian_phone(value: str) -> None:
    if value:
        normalize_indian_phone(value)


def format_indian_phone(value: str | None) -> str:
    if not value:
        return ""
    digits = re.sub(r"\D", "", str(value))
    if digits.startswith("91") and len(digits) == 12:
        local = digits[2:]
        return f"+91 {local[:5]} {local[5:]}"
    return str(value)


def validate_indian_pin_code(value: str) -> None:
    cleaned = str(value or "").strip()
    if cleaned and not INDIAN_PIN_REGEX.match(cleaned):
        raise ValidationError("Enter a valid 6-digit Indian PIN code.")


def format_inr(amount: Decimal | float | int | str | None) -> str:
    """Format monetary values in Indian Rupees using Indian digit grouping (e.g. ₹1,25,000.00)."""
    if amount is None:
        return "₹0.00"
    try:
        dec = Decimal(str(amount)).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        return "₹0.00"
    negative = dec < 0
    dec = abs(dec)
    whole, frac = f"{dec:.2f}".split(".")
    if len(whole) > 3:
        last3 = whole[-3:]
        rest = whole[:-3]
        groups = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        whole_fmt = ",".join(groups) + "," + last3
    else:
        whole_fmt = whole
    sign = "-" if negative else ""
    return f"{sign}₹{whole_fmt}.{frac}"


def format_date_ist(value: date | datetime | None) -> str:
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.astimezone(IST).strftime("%d-%m-%Y")
    return value.strftime("%d-%m-%Y")


def format_datetime_ist(value: datetime | None) -> str:
    if value is None:
        return ""
    return value.astimezone(IST).strftime("%d-%m-%Y %H:%M IST")
