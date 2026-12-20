import { api, API_BASE_URL, tokenStorage } from "./api";
import type { PaginatedResponse } from "@/types/auth";

export interface ProductCategory {
  id: string;
  name: string;
  slug: string;
  description: string;
  is_active: boolean;
  product_count: number;
}

export interface Product {
  id: string;
  sku: string;
  name: string;
  description: string;
  category: string;
  category_name: string;
  unit_of_measurement: string;
  selling_price_inr: string;
  cost_price_inr: string;
  gst_rate: string;
  price_display: string;
  gsm_weight: number | null;
  available_stock: number | null;
  is_active: boolean;
}

export interface OrderItem {
  id: string;
  product: string;
  product_sku: string;
  product_name: string;
  quantity: number;
  unit_price_inr: string;
  unit_price_display: string;
  gst_rate: string;
  line_total_inr: string;
  line_total_display: string;
}

export interface Order {
  id: string;
  order_number: string;
  customer_code: string;
  customer_name: string;
  customer_company: string;
  contact_phone_display: string;
  formatted_address: string;
  city: string;
  state: string;
  pin_code: string;
  status: string;
  allowed_next_statuses: string[];
  subtotal_display: string;
  tax_display: string;
  total_inr: string;
  total_display: string;
  order_date_display: string;
  expected_delivery_display: string;
  items: OrderItem[];
  timeline: Array<{
    id: string;
    previous_status: string;
    new_status: string;
    note: string;
    changed_by_name: string;
    timestamp_display: string;
  }>;
}

export interface SupportTicket {
  id: string;
  ticket_number: string;
  customer_name: string;
  subject: string;
  description: string;
  priority: string;
  status: string;
  assigned_to_name: string;
  created_at: string;
}

export interface Warehouse {
  id: string;
  code: string;
  name: string;
  contact_phone_display: string;
  city: string;
  district: string;
  state: string;
  pin_code: string;
  formatted_address: string;
  latitude: string | null;
  longitude: string | null;
  manager_name: string;
  total_capacity_units: number;
  used_capacity_units: number;
  capacity_utilization_pct: number | null;
  products_stored_count: number;
  is_active: boolean;
}

export interface ShipmentEvent {
  id: string;
  previous_status: string;
  new_status: string;
  location: string;
  description: string;
  updated_by_name: string;
  timestamp_display: string;
}

export interface Shipment {
  id: string;
  tracking_id: string;
  order_number: string;
  customer_name: string;
  origin_warehouse: string;
  origin_warehouse_code: string;
  origin_warehouse_name: string;
  origin_city: string;
  city: string;
  state: string;
  pin_code: string;
  formatted_address: string;
  contact_phone_display: string;
  origin_lat: string | null;
  origin_lng: string | null;
  dest_lat: string | null;
  dest_lng: string | null;
  current_location_name: string;
  current_lat: string | null;
  current_lng: string | null;
  last_location_display: string;
  is_location_stale: boolean;
  is_simulated_tracking: boolean;
  estimated_distance_km: string | null;
  assigned_to_name: string;
  vehicle_number: string;
  priority: string;
  status: string;
  delay_reason: string;
  expected_delivery_display: string;
  actual_delivery_display: string;
  events: ShipmentEvent[];
}

export interface InventoryRecord {
  id: string;
  product: string;
  product_sku: string;
  product_name: string;
  unit_of_measurement: string;
  warehouse: string;
  warehouse_code: string;
  warehouse_name: string;
  warehouse_city: string;
  current_stock: number;
  reserved_stock: number;
  available_stock: number;
  minimum_stock: number;
  reorder_level: number;
  stock_status: string;
  stock_value_display: string;
}

export interface InventoryTx {
  id: string;
  product_sku: string;
  warehouse_code: string;
  transaction_type: string;
  quantity: number;
  previous_stock: number;
  updated_stock: number;
  reference_number: string;
  reason: string;
  performed_by_name: string;
  timestamp_display: string;
}

export interface ForecastItem {
  product_id: string;
  product_sku: string;
  product_name: string;
  available_stock: number;
  reorder_level: number;
  horizon_days: number;
  data_points: number;
  data_sufficiency: string;
  model_version: string;
  daily_avg_demand: number | null;
  expected_demand: number | null;
  projected_stock_end: number;
  shortage_risk: string;
  suggested_reorder_qty: number;
  suggested_reorder_days: number | null;
  r2_score: number | null;
  explanation: string;
}

export interface SupplierScorecard {
  supplier_id: string;
  supplier_code: string;
  supplier_name: string;
  city: string;
  state: string;
  is_demo_supplier: boolean;
  data_sufficiency: string;
  status_note: string;
  total_purchase_orders: number;
  total_deliveries_recorded: number;
  on_time_delivery_pct: number | null;
  order_completion_pct: number | null;
  average_delay_days: number | null;
  quality_acceptance_pct: number | null;
  rejection_pct: number | null;
  overall_reliability_score: number | null;
  rating_band: string;
  formula_weights: Record<string, number>;
}

export interface Supplier {
  id: string;
  supplier_code: string;
  name: string;
  contact_person: string;
  phone: string;
  phone_display: string;
  email: string;
  city: string;
  state: string;
  pin_code: string;
  category: string;
  is_active: boolean;
  is_demo_supplier: boolean;
  reliability_score: number | null;
  rating_band: string;
}

export interface PurchaseOrder {
  id: string;
  po_number: string;
  supplier: string;
  supplier_name: string;
  destination_warehouse: string;
  warehouse_code: string;
  warehouse_name: string;
  order_date_display: string;
  expected_delivery_display: string;
  status: string;
  total_display: string;
  items: Array<{
    id: string;
    product_sku: string;
    product_name: string;
    ordered_quantity: number;
    received_quantity: number;
    outstanding_quantity: number;
    line_total_display: string;
  }>;
}

export interface NotificationItem {
  id: string;
  title: string;
  message: string;
  category: string;
  severity: string;
  is_read: boolean;
  created_at_display: string;
}

export const nexusService = {
  // Catalog & Orders
  listCategories: async () => (await api.get<ProductCategory[]>("/product-categories/")).data,
  listProducts: async (params?: { search?: string; category?: string; product_type?: "finished_good" | "raw_material" }) =>
    (await api.get<PaginatedResponse<Product>>("/products/", { params })).data,
  listOrders: async (params?: { search?: string; status?: string }) =>
    (await api.get<PaginatedResponse<Order>>("/orders/", { params })).data,
  createOrder: async (payload: {
    items: Array<{ product: string; quantity: number }>;
    contact_phone: string;
    address_line1: string;
    locality?: string;
    city: string;
    state: string;
    pin_code: string;
    notes?: string;
  }) => (await api.post<Order>("/orders/", payload)).data,
  updateOrderStatus: async (id: string, status: string, note = "") =>
    (await api.patch<Order>(`/orders/${id}/status/`, { status, note })).data,
  cancelOrder: async (id: string, reason: string) =>
    (await api.post<Order>(`/orders/${id}/cancel/`, { reason })).data,
  listSupportTickets: async () => (await api.get<PaginatedResponse<SupportTicket>>("/support-tickets/")).data,
  createSupportTicket: async (payload: { subject: string; description: string; priority: string }) =>
    (await api.post<SupportTicket>("/support-tickets/", payload)).data,

  // Warehouses & Shipments
  listWarehouses: async () => (await api.get<PaginatedResponse<Warehouse>>("/warehouses/")).data,
  listShipments: async (params?: { search?: string; status?: string }) =>
    (await api.get<PaginatedResponse<Shipment>>("/shipments/", { params })).data,
  trackPublic: async (trackingId: string) =>
    (await api.get(`/shipments/track/${encodeURIComponent(trackingId)}/`)).data,
  reportDelay: async (id: string, payload: { delay_reason: string; expected_delivery_date?: string }) =>
    (await api.post<Shipment>(`/shipments/${id}/report-delay/`, payload)).data,
  confirmDelivery: async (id: string, payload: { delivery_notes?: string }) =>
    (await api.post<Shipment>(`/shipments/${id}/confirm-delivery/`, payload)).data,
  addShipmentEvent: async (id: string, payload: { new_status: string; location: string; description: string }) =>
    (await api.post(`/shipments/${id}/events/`, payload)).data,
  getLocationHistory: async (id: string) =>
    (await api.get<Array<{ id: string; latitude: string; longitude: string; speed_kmh: string | null; location_name: string; source: string; recorded_at_display: string }>>(`/shipments/${id}/location-history/`)).data,

  // Inventory & Forecasting
  listInventory: async (params?: { search?: string; warehouse?: string }) =>
    (await api.get<PaginatedResponse<InventoryRecord>>("/inventory/", { params })).data,
  listInventoryAlerts: async () => (await api.get<InventoryRecord[]>("/inventory/alerts/")).data,
  listInventoryTransactions: async () =>
    (await api.get<PaginatedResponse<InventoryTx>>("/inventory/transactions/")).data,
  stockIn: async (payload: { product: string; warehouse: string; quantity: number; reason?: string }) =>
    (await api.post("/inventory/stock-in/", payload)).data,
  stockOut: async (payload: { product: string; warehouse: string; quantity: number; reason?: string; is_damaged?: boolean }) =>
    (await api.post("/inventory/stock-out/", payload)).data,
  transferStock: async (payload: { product: string; from_warehouse: string; to_warehouse: string; quantity: number; reason?: string }) =>
    (await api.post("/inventory/transfer/", payload)).data,
  getInventoryForecast: async (horizonDays = 14) =>
    (await api.get<ForecastItem[]>(`/ai/inventory-forecast/?horizon_days=${horizonDays}`)).data,

  // Suppliers & Procurement
  listSuppliers: async () => (await api.get<PaginatedResponse<Supplier>>("/suppliers/")).data,
  createSupplier: async (payload: Partial<Supplier>) => (await api.post<Supplier>("/suppliers/", payload)).data,
  compareSuppliers: async () => (await api.get<SupplierScorecard[]>("/suppliers/compare/")).data,
  listPOs: async () => (await api.get<PaginatedResponse<PurchaseOrder>>("/purchase-orders/")).data,
  createPO: async (payload: {
    supplier: string;
    destination_warehouse: string;
    expected_delivery_date: string;
    items: Array<{ product: string; ordered_quantity: number }>;
  }) => (await api.post<PurchaseOrder>("/purchase-orders/", payload)).data,
  approvePO: async (id: string) => (await api.post<PurchaseOrder>(`/purchase-orders/${id}/approve/`)).data,
  receivePO: async (id: string, items: Array<{ item_id: string; received_quantity: number; rejected_quantity: number }>) =>
    (await api.post<PurchaseOrder>(`/purchase-orders/${id}/receive/`, { items })).data,

  // AI Control Tower & Routing
  getControlTower: async () => (await api.get("/ai/control-tower/")).data,
  getDelayPredictions: async () => (await api.get("/ai/delay-predictions/")).data,
  getSupplierInsights: async () => (await api.get("/ai/supplier-insights/")).data,
  optimizeRoute: async (payload: {
    origin: { label: string; lat: number; lng: number };
    stops: Array<{ label: string; lat: number; lng: number; priority: string }>;
  }) => (await api.post("/ai/route-optimization/", payload)).data,

  // Notifications
  listNotifications: async () => (await api.get<PaginatedResponse<NotificationItem>>("/notifications/")).data,
  getUnreadCount: async () => (await api.get<{ unread: number }>("/notifications/unread-count/")).data,
  markNotificationRead: async (id: string) => (await api.patch(`/notifications/${id}/read/`)).data,
  markAllNotificationsRead: async () => (await api.post("/notifications/mark-all-read/")).data,

  // Analytics & Report Exports
  getAnalyticsOverview: async () => (await api.get("/analytics/overview/")).data,
  getOrderAnalytics: async () => (await api.get("/analytics/orders/")).data,
  getShipmentAnalytics: async () => (await api.get("/analytics/shipments/")).data,
  getInventoryAnalytics: async () => (await api.get("/analytics/inventory/")).data,
  getWarehouseAnalytics: async () => (await api.get("/analytics/warehouses/")).data,
  downloadReport: async (reportType: string, format: "csv" | "pdf") => {
    const token = tokenStorage.getAccess();
    const res = await fetch(`${API_BASE_URL}/analytics/reports/${reportType}/?format=${format}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) throw new Error("Report export failed.");
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `nexus-${reportType}-report.${format}`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },
};
