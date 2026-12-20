"""Idempotent India-localized demonstration dataset for local development (DEV ONLY)."""
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from customers.models import CustomerProfile, SupportTicket
from inventory.models import Inventory
from inventory.services import apply_stock_in
from notifications.services import create_notification
from orders.models import Order, OrderItem, OrderStatusEvent
from procurement.models import PurchaseOrder, PurchaseOrderItem
from products.models import Product, ProductCategory
from shipments.models import Shipment, ShipmentEvent
from shipments.views import haversine_km
from suppliers.models import Supplier, SupplierDelivery
from warehouses.models import Warehouse


class Command(BaseCommand):
    help = "Seed realistic, clearly labeled India-localized NEXUS demo data (DEV ONLY)."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("seed_nexus_demo is restricted to development mode (DEBUG=True).")

        call_command("seed_demo")

        joel = User.objects.get(email="admin@nexus-demo.local")
        manasa = User.objects.get(email="warehouse@nexus-demo.local")
        harish = User.objects.get(email="logistics@nexus-demo.local")
        arjun = User.objects.get(email="procurement@nexus-demo.local")
        priya = User.objects.get(email="employee@nexus-demo.local")
        rahul = User.objects.get(email="rahul@nexus-demo.local")
        ananya = User.objects.get(email="ananya@nexus-demo.local")
        kiran = User.objects.get(email="kiran@nexus-demo.local")

        # 1. Indian Warehouses (real city coordinates)
        wh_specs = [
            ("WH-BLR-01", "Peenya Central Paper Hub (Demo)", "Peenya Industrial Area", "Bengaluru", "Bengaluru Urban", "Karnataka", "560058", "13.0285", "77.5197", "+918040112201", 25000, manasa),
            ("WH-MYS-01", "Mysuru Hebbal Depot (Demo)", "Hebbal Industrial Estate", "Mysuru", "Mysuru", "Karnataka", "570016", "12.3450", "76.6200", "+918214011202", 12000, manasa),
            ("WH-CHN-01", "Ambattur South Hub (Demo)", "Ambattur Industrial Estate", "Chennai", "Chennai", "Tamil Nadu", "600058", "13.0982", "80.1618", "+914440112203", 18000, manasa),
            ("WH-HYD-01", "Uppal Deccan Hub (Demo)", "Uppal Industrial Area", "Hyderabad", "Medchal-Malkajgiri", "Telangana", "500039", "17.4058", "78.5591", "+914040112204", 16000, manasa),
            ("WH-PNQ-01", "Chakan West Park (Demo)", "Chakan MIDC Phase II", "Pune", "Pune", "Maharashtra", "410501", "18.7606", "73.8636", "+912040112205", 15000, manasa),
        ]
        warehouses = {}
        for code, name, loc, city, dist, state, pin, lat, lng, phone, cap, mgr in wh_specs:
            wh, _ = Warehouse.objects.get_or_create(
                code=code,
                defaults={
                    "name": name,
                    "locality": loc,
                    "address_line1": f"Plot 14, {loc}",
                    "city": city,
                    "district": dist,
                    "state": state,
                    "pin_code": pin,
                    "country": "India",
                    "latitude": Decimal(lat),
                    "longitude": Decimal(lng),
                    "contact_phone": phone,
                    "total_capacity_units": cap,
                    "manager": mgr,
                },
            )
            warehouses[code] = wh

        # 2. Product Categories & INR Products
        cat_specs = [
            ("office-paper", "Office & Copier Paper", "Standard A4/A3 copier and laser printer reams"),
            ("packaging-paper", "Kraft & Packaging", "Corrugation kraft rolls and eco-friendly board"),
            ("specialty-paper", "Specialty & Coated", "Glossy art paper, matte brochure, and archival stock"),
            ("eco-recycled", "Recycled & Sustainable", "FSC-aligned recycled paper aligned with SDG 12"),
        ]
        cats = {}
        for slug, name, desc in cat_specs:
            c, _ = ProductCategory.objects.get_or_create(slug=slug, defaults={"name": name, "description": desc})
            cats[slug] = c

        prod_specs = [
            ("NX-A4-75", "A4 Copier Paper 75 GSM (500 Sheets)", "office-paper", "Ream", "265.00", "195.00", "12.00", 75),
            ("NX-A4-80", "A4 Executive Bond 80 GSM (500 Sheets)", "office-paper", "Ream", "310.00", "230.00", "12.00", 80),
            ("NX-A3-80", "A3 Precision Copier 80 GSM", "office-paper", "Ream", "610.00", "460.00", "12.00", 80),
            ("NX-KRF-120", "Virgin Kraft Roll 120 GSM (50 kg)", "packaging-paper", "Roll", "2450.00", "1850.00", "18.00", 120),
            ("NX-BOX-150", "Corrugated Duplex Board 150 GSM", "packaging-paper", "Bundle", "1780.00", "1320.00", "18.00", 150),
            ("NX-ART-170", "Coated Gloss Art Paper 170 GSM", "specialty-paper", "Ream", "890.00", "680.00", "12.00", 170),
            ("NX-MAT-130", "Matte Brochure Stock 130 GSM", "specialty-paper", "Ream", "740.00", "550.00", "12.00", 130),
            ("NX-REC-70", "EcoCycle Recycled A4 70 GSM", "eco-recycled", "Ream", "240.00", "175.00", "12.00", 70),
        ]
        products = {}
        for sku, name, cslug, uom, sell, cost, gst, gsm in prod_specs:
            p, _ = Product.objects.get_or_create(
                sku=sku,
                defaults={
                    "name": name,
                    "category": cats[cslug],
                    "unit_of_measurement": uom,
                    "selling_price_inr": Decimal(sell),
                    "cost_price_inr": Decimal(cost),
                    "gst_rate": Decimal(gst),
                    "gsm_weight": gsm,
                    "currency": "INR",
                },
            )
            products[sku] = p

        # 3. Initial Multi-Warehouse Inventory (only when no stock rows exist yet)
        if Inventory.objects.count() == 0:
            stock_matrix = [
                ("WH-BLR-01", "NX-A4-75", 920, 80, 150),
                ("WH-BLR-01", "NX-A4-80", 640, 60, 120),
                ("WH-BLR-01", "NX-A3-80", 38, 25, 60),    # Low stock alert
                ("WH-BLR-01", "NX-KRF-120", 14, 15, 30),  # Critical alert
                ("WH-BLR-01", "NX-ART-170", 280, 40, 80),
                ("WH-BLR-01", "NX-REC-70", 750, 100, 200),
                ("WH-MYS-01", "NX-A4-75", 410, 50, 100),
                ("WH-MYS-01", "NX-MAT-130", 28, 20, 50),  # Low stock alert
                ("WH-CHN-01", "NX-A4-75", 620, 60, 120),
                ("WH-CHN-01", "NX-BOX-150", 190, 30, 60),
                ("WH-HYD-01", "NX-A4-80", 480, 50, 100),
                ("WH-PNQ-01", "NX-KRF-120", 110, 20, 40),
            ]
            for wh_code, sku, qty, min_s, reorder in stock_matrix:
                apply_stock_in(
                    product=products[sku],
                    warehouse=warehouses[wh_code],
                    quantity=qty,
                    actor=manasa,
                    reference_number="INIT-SEED",
                    reason="Initial India demo warehouse opening balance",
                )
                Inventory.objects.filter(product=products[sku], warehouse=warehouses[wh_code]).update(
                    minimum_stock=min_s, reorder_level=reorder
                )

        # 4. Indian Customer Profiles
        cust_specs = [
            (rahul, "CUST-KA-101", "Cauvery Print House (Demo)", "+919880122001", "42 Indiranagar 100ft Rd", "Indiranagar", "Bengaluru", "Bengaluru Urban", "Karnataka", "560038"),
            (ananya, "CUST-KA-102", "Deccan Packaging & Paper (Demo)", "+919880122002", "18 Sayyaji Rao Road", "Devaraja Mohalla", "Mysuru", "Mysuru", "Karnataka", "570001"),
            (kiran, "CUST-TN-103", "Coromandel Press Works (Demo)", "+919880122003", "9 Anna Salai", "Guindy", "Chennai", "Chennai", "Tamil Nadu", "600032"),
        ]
        customers = {}
        for u, code, comp, phone, addr, loc, city, dist, state, pin in cust_specs:
            cp, _ = CustomerProfile.objects.get_or_create(
                user=u,
                defaults={
                    "customer_code": code,
                    "company_name": comp,
                    "phone": phone,
                    "address_line1": addr,
                    "locality": loc,
                    "city": city,
                    "district": dist,
                    "state": state,
                    "pin_code": pin,
                    "country": "India",
                },
            )
            customers[code] = cp

        # 5. Indian Demo Suppliers + Historical Delivery Records
        sup_specs = [
            ("SUP-KA-01", "Kaveri Eco Mills Pvt Ltd (Demo)", "Suresh Rao", "+919845091001", "sales@kaveri-demo.local", "Mandya", "Mandya", "Karnataka", "571401", "Paper Mill"),
            ("SUP-TN-02", "Nilgiri Pulp & Paper (Demo)", "Meena Krishnan", "+919840091002", "orders@nilgiri-demo.local", "Coimbatore", "Coimbatore", "Tamil Nadu", "641018", "Paper Mill"),
            ("SUP-MH-03", "Sahyadri Kraft Works (Demo)", "Vikram Deshmukh", "+919820091003", "supply@sahyadri-demo.local", "Pune", "Pune", "Maharashtra", "411019", "Packaging"),
            ("SUP-TS-04", "Godavari Board Co. (Demo)", "Lakshmi Reddy", "+919849091004", "info@godavari-demo.local", "Hyderabad", "Hyderabad", "Telangana", "500018", "Board & Duplex"),
        ]
        suppliers = {}
        for code, name, contact, phone, email, city, dist, state, pin, cat in sup_specs:
            sup, _ = Supplier.objects.get_or_create(
                supplier_code=code,
                defaults={
                    "name": name,
                    "contact_person": contact,
                    "phone": phone,
                    "email": email,
                    "address_line1": f"Industrial Estate, {city}",
                    "city": city,
                    "district": dist,
                    "state": state,
                    "pin_code": pin,
                    "country": "India",
                    "category": cat,
                    "is_demo_supplier": True,
                },
            )
            suppliers[code] = sup

        today = timezone.localdate()
        if SupplierDelivery.objects.count() == 0:
            deliv_data = [
                # Kaveri: Excellent
                ("SUP-KA-01", "PO-HIST-01", -25, -25, 200, 200, 198, 2, "Minor outer wrap crease"),
                ("SUP-KA-01", "PO-HIST-02", -12, -13, 300, 300, 300, 0, "Arrived 1 day early, 100% QC pass"),
                ("SUP-KA-01", "PO-HIST-03", -3, -3, 250, 250, 248, 2, "Clean palletization"),
                # Nilgiri: Reliable
                ("SUP-TN-02", "PO-HIST-04", -20, -19, 150, 150, 145, 5, "1 day transit delay"),
                ("SUP-TN-02", "PO-HIST-05", -7, -7, 180, 175, 172, 3, "5 reams short shipped"),
                # Sahyadri: Watchlist / Delayed
                ("SUP-MH-03", "PO-HIST-06", -18, -14, 120, 100, 88, 12, "Moisture edge damage on kraft rolls"),
                ("SUP-MH-03", "PO-HIST-07", -5, -1, 100, 90, 76, 14, "4-day delay + GSM variance"),
                # Godavari: Reliable
                ("SUP-TS-04", "PO-HIST-08", -15, -15, 200, 200, 196, 4, "Standard quality"),
                ("SUP-TS-04", "PO-HIST-09", -4, -3, 160, 160, 158, 2, "1 day delay"),
            ]
            for scode, pref, exp_off, act_off, ord_q, rec_q, acc_q, rej_q, notes in deliv_data:
                SupplierDelivery.objects.create(
                    supplier=suppliers[scode],
                    purchase_order_ref=pref,
                    expected_delivery_date=today + timedelta(days=exp_off),
                    actual_delivery_date=today + timedelta(days=act_off),
                    ordered_quantity=ord_q,
                    received_quantity=rec_q,
                    accepted_quantity=acc_q,
                    rejected_quantity=rej_q,
                    quality_notes=notes,
                )

        # 6. Historical Orders across 12 days (enables real Scikit-learn demand trend regression!)
        if Order.objects.count() == 0:
            order_plan = [
                (customers["CUST-KA-101"], "NX-A4-75", 45, -12, "delivered"),
                (customers["CUST-KA-102"], "NX-A4-75", 52, -10, "delivered"),
                (customers["CUST-TN-103"], "NX-A4-75", 60, -8, "delivered"),
                (customers["CUST-KA-101"], "NX-A4-75", 68, -6, "delivered"),
                (customers["CUST-KA-102"], "NX-A4-75", 75, -4, "dispatched"),
                (customers["CUST-TN-103"], "NX-A4-75", 82, -2, "packed"),
                (customers["CUST-KA-101"], "NX-A4-75", 90, 0, "confirmed"),
                (customers["CUST-KA-101"], "NX-KRF-120", 12, -9, "delivered"),
                (customers["CUST-KA-102"], "NX-KRF-120", 18, -5, "dispatched"),
                (customers["CUST-TN-103"], "NX-KRF-120", 22, -1, "pending"),
                (customers["CUST-KA-102"], "NX-A3-80", 24, -7, "delivered"),
                (customers["CUST-KA-101"], "NX-A3-80", 30, -2, "processing"),
            ]
            for cust, sku, qty, day_off, st in order_plan:
                prod = products[sku]
                sub = (prod.selling_price_inr * qty).quantize(Decimal("0.01"))
                tax = (sub * prod.gst_rate / Decimal("100")).quantize(Decimal("0.01"))
                odt = timezone.now() + timedelta(days=day_off)
                ord_obj = Order.objects.create(
                    customer=cust,
                    created_by=cust.user,
                    contact_phone=cust.phone,
                    address_line1=cust.address_line1,
                    locality=cust.locality,
                    city=cust.city,
                    district=cust.district,
                    state=cust.state,
                    pin_code=cust.pin_code,
                    country="India",
                    status=st,
                    subtotal_inr=sub,
                    tax_inr=tax,
                    total_inr=sub + tax,
                    order_date=odt,
                    expected_delivery_date=today + timedelta(days=day_off + 3),
                )
                OrderItem.objects.create(
                    order=ord_obj,
                    product=prod,
                    quantity=qty,
                    unit_price_inr=prod.selling_price_inr,
                    gst_rate=prod.gst_rate,
                    tax_inr=tax,
                    line_total_inr=sub + tax,
                )
                OrderStatusEvent.objects.create(
                    order=ord_obj,
                    previous_status="",
                    new_status=st,
                    note=f"Seeded demo order ({st}).",
                    changed_by=joel,
                )

        # 7. Indian Shipments across key South & West India corridors (clearly simulated)
        if Shipment.objects.count() == 0:
            route_specs = [
                ("WH-BLR-01", "Mysuru", "Karnataka", "570001", "12.2958", "76.6394", "Ramanagara", "12.7150", "77.2810", "in_transit", "standard", "KA-01-AB-4421", ""),
                ("WH-BLR-01", "Chennai", "Tamil Nadu", "600032", "13.0827", "80.2707", "Krishnagiri Toll", "12.5186", "78.2137", "delayed", "high", "KA-03-CD-8812", "NH-48 traffic bottleneck near Hosur"),
                ("WH-BLR-01", "Hyderabad", "Telangana", "500039", "17.3850", "78.4867", "Anantapur Bypass", "14.6819", "77.6006", "in_transit", "express", "KA-05-EF-2026", ""),
                ("WH-BLR-01", "Mangaluru", "Karnataka", "575001", "12.9141", "74.8560", "Hassan Depot", "13.0033", "76.1004", "out_for_delivery", "standard", "KA-19-GH-5510", ""),
                ("WH-BLR-01", "Pune", "Maharashtra", "411001", "18.5204", "73.8567", "Belagavi Hub", "15.8497", "74.4977", "dispatched", "high", "MH-12-JK-9901", ""),
                ("WH-CHN-01", "Coimbatore", "Tamil Nadu", "641018", "11.0168", "76.9558", "Coimbatore Central", "11.0168", "76.9558", "delivered", "standard", "TN-09-LM-3140", ""),
            ]
            cust_list = list(customers.values())
            for idx, (whc, city, state, pin, dlat, dlng, cloc, clat, clng, st, prio, veh, dreason) in enumerate(route_specs):
                wh = warehouses[whc]
                cust = cust_list[idx % len(cust_list)]
                sh = Shipment.objects.create(
                    customer=cust,
                    origin_warehouse=wh,
                    contact_phone=cust.phone,
                    address_line1=f"Demo Delivery Hub {idx + 1}, {city}",
                    city=city,
                    state=state,
                    pin_code=pin,
                    country="India",
                    origin_lat=wh.latitude,
                    origin_lng=wh.longitude,
                    dest_lat=Decimal(dlat),
                    dest_lng=Decimal(dlng),
                    current_location_name=f"{cloc} (Simulated)",
                    current_lat=Decimal(clat),
                    current_lng=Decimal(clng),
                    is_simulated_tracking=True,
                    estimated_distance_km=haversine_km(wh.latitude, wh.longitude, dlat, dlng),
                    assigned_to=priya if idx % 2 == 0 else kiran,
                    vehicle_number=veh,
                    priority=prio,
                    status=st,
                    delay_reason=dreason,
                    expected_delivery_date=today + timedelta(days=2 if st != "delivered" else -1),
                    actual_delivery_date=timezone.now() - timedelta(days=1) if st == "delivered" else None,
                    dispatched_at=timezone.now() - timedelta(days=2),
                )
                ShipmentEvent.objects.create(
                    shipment=sh,
                    previous_status="",
                    new_status="created",
                    location=f"{wh.name}, {wh.city}",
                    latitude=wh.latitude,
                    longitude=wh.longitude,
                    description="Shipment created from Indian hub (simulated demo).",
                    updated_by=harish,
                )
                ShipmentEvent.objects.create(
                    shipment=sh,
                    previous_status="created",
                    new_status=st,
                    location=f"{cloc} (Simulated)",
                    latitude=Decimal(clat),
                    longitude=Decimal(clng),
                    description=dreason or f"Milestone update: {st.replace('_', ' ').title()}.",
                    updated_by=priya,
                )

        # 8. Sample Purchase Orders
        if PurchaseOrder.objects.count() == 0:
            po_specs = [
                ("SUP-KA-01", "WH-BLR-01", "NX-A4-75", 400, "approved", 4),
                ("SUP-MH-03", "WH-BLR-01", "NX-KRF-120", 60, "draft", 6),
                ("SUP-TN-02", "WH-MYS-01", "NX-MAT-130", 120, "ordered", 3),
            ]
            for scode, whc, sku, qty, st, eta in po_specs:
                prod = products[sku]
                sub = (prod.cost_price_inr * qty).quantize(Decimal("0.01"))
                tax = (sub * prod.gst_rate / Decimal("100")).quantize(Decimal("0.01"))
                po = PurchaseOrder.objects.create(
                    supplier=suppliers[scode],
                    destination_warehouse=warehouses[whc],
                    created_by=arjun,
                    approved_by=arjun if st != "draft" else None,
                    expected_delivery_date=today + timedelta(days=eta),
                    status=st,
                    subtotal_inr=sub,
                    tax_inr=tax,
                    total_inr=sub + tax,
                )
                PurchaseOrderItem.objects.create(
                    purchase_order=po,
                    product=prod,
                    ordered_quantity=qty,
                    unit_cost_inr=prod.cost_price_inr,
                    gst_rate=prod.gst_rate,
                    tax_inr=tax,
                    line_total_inr=sub + tax,
                )

        # 9. Sample Support Ticket & Notifications
        if SupportTicket.objects.count() == 0:
            SupportTicket.objects.create(
                customer=customers["CUST-KA-101"],
                subject="Urgent dispatch confirmation for Bengaluru–Chennai route",
                description="Please confirm revised ETA for our kraft paper consignment.",
                priority="high",
                status="in_progress",
                assigned_to=priya,
            )

        if joel.notifications.count() == 0:
            create_notification(
                recipient=joel,
                title="Low Stock Alert: NX-KRF-120 (Critical)",
                message="Peenya Central Paper Hub (Bengaluru) has 14 rolls of Kraft Paper remaining — below minimum stock.",
                category="inventory",
                severity="critical",
                related_object_type="Product",
            )
            create_notification(
                recipient=joel,
                title="Shipment Delayed on NH-48 (Chennai Route)",
                message="One active Bengaluru → Chennai shipment is flagged delayed near Hosur. Open AI Control Tower to review.",
                category="shipments",
                severity="warning",
                related_object_type="Shipment",
            )

        call_command("seed_raw_materials")

        self.stdout.write(
            self.style.SUCCESS(
                "Complete Indian NEXUS demo ecosystem seeded: 5 warehouses, 8 INR finished products, "
                "10 raw material inputs, 4 suppliers with scorecards, 12 orders, 6 simulated Indian shipments, 3 POs."
            )
        )
