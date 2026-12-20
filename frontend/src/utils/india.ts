export const INDIAN_STATES = [
  "Andhra Pradesh",
  "Delhi",
  "Goa",
  "Gujarat",
  "Karnataka",
  "Kerala",
  "Madhya Pradesh",
  "Maharashtra",
  "Rajasthan",
  "Tamil Nadu",
  "Telangana",
  "Uttar Pradesh",
  "West Bengal",
] as const;

export const INDIAN_CITY_COORDS: Record<string, { state: string; district: string; lat: number; lng: number }> = {
  Bengaluru: { state: "Karnataka", district: "Bengaluru Urban", lat: 12.9716, lng: 77.5946 },
  Mysuru: { state: "Karnataka", district: "Mysuru", lat: 12.2958, lng: 76.6394 },
  Mangaluru: { state: "Karnataka", district: "Dakshina Kannada", lat: 12.9141, lng: 74.856 },
  Hubballi: { state: "Karnataka", district: "Dharwad", lat: 15.3647, lng: 75.124 },
  Belagavi: { state: "Karnataka", district: "Belagavi", lat: 15.8497, lng: 74.4977 },
  Tumakuru: { state: "Karnataka", district: "Tumakuru", lat: 13.3379, lng: 77.1173 },
  Chennai: { state: "Tamil Nadu", district: "Chennai", lat: 13.0827, lng: 80.2707 },
  Coimbatore: { state: "Tamil Nadu", district: "Coimbatore", lat: 11.0168, lng: 76.9558 },
  Madurai: { state: "Tamil Nadu", district: "Madurai", lat: 9.9252, lng: 78.1198 },
  Salem: { state: "Tamil Nadu", district: "Salem", lat: 11.6643, lng: 78.146 },
  Kochi: { state: "Kerala", district: "Ernakulam", lat: 9.9312, lng: 76.2673 },
  Thiruvananthapuram: { state: "Kerala", district: "Thiruvananthapuram", lat: 8.5241, lng: 76.9366 },
  Kozhikode: { state: "Kerala", district: "Kozhikode", lat: 11.2588, lng: 75.7804 },
  Mumbai: { state: "Maharashtra", district: "Mumbai Suburban", lat: 19.076, lng: 72.8777 },
  Pune: { state: "Maharashtra", district: "Pune", lat: 18.5204, lng: 73.8567 },
  Nagpur: { state: "Maharashtra", district: "Nagpur", lat: 21.1458, lng: 79.0882 },
  Hyderabad: { state: "Telangana", district: "Hyderabad", lat: 17.385, lng: 78.4867 },
  Warangal: { state: "Telangana", district: "Warangal", lat: 17.9689, lng: 79.5941 },
};

export const INDIAN_CITY_LIST = Object.keys(INDIAN_CITY_COORDS);

export function formatINR(value: number | string | null | undefined): string {
  const num = Number(value ?? 0);
  if (!Number.isFinite(num)) return "₹0.00";
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(num);
}

export function formatDateIST(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return new Intl.DateTimeFormat("en-GB", {
    timeZone: "Asia/Kolkata",
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  })
    .format(d)
    .replace(/\//g, "-");
}

export function formatDateTimeIST(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  const datePart = formatDateIST(iso);
  const timePart = new Intl.DateTimeFormat("en-GB", {
    timeZone: "Asia/Kolkata",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).format(d);
  return `${datePart} ${timePart} IST`;
}

export function extractLocal10Digits(raw: string): string {
  const digits = (raw || "").replace(/\D/g, "");
  if (digits.startsWith("91") && digits.length === 12) return digits.slice(2);
  if (digits.startsWith("0") && digits.length === 11) return digits.slice(1);
  return digits.slice(0, 10);
}

export function toE164India(local10: string): string {
  const d = local10.replace(/\D/g, "");
  if (!d) return "";
  return `+91${d.slice(0, 10)}`;
}

export function isValidIndianMobile(value: string): boolean {
  const local = extractLocal10Digits(value);
  return /^[6-9]\d{9}$/.test(local);
}

export function isValidIndianPin(pin: string): boolean {
  return /^[1-9]\d{5}$/.test((pin || "").trim());
}

export function formatIndianPhone(value: string | null | undefined): string {
  if (!value) return "—";
  const local = extractLocal10Digits(value);
  if (local.length === 10) return `+91 ${local.slice(0, 5)} ${local.slice(5)}`;
  return value;
}
