"""Canonical RBAC role codes and permission definitions for NEXUS."""

ROLE_SUPER_ADMIN = "super_admin"
ROLE_OPERATIONS_ADMIN = "operations_admin"
ROLE_WAREHOUSE_MANAGER = "warehouse_manager"
ROLE_LOGISTICS_MANAGER = "logistics_manager"
ROLE_PROCUREMENT_MANAGER = "procurement_manager"
ROLE_EMPLOYEE = "employee"
ROLE_CUSTOMER = "customer"

ALL_ROLE_CODES = [
    ROLE_SUPER_ADMIN,
    ROLE_OPERATIONS_ADMIN,
    ROLE_WAREHOUSE_MANAGER,
    ROLE_LOGISTICS_MANAGER,
    ROLE_PROCUREMENT_MANAGER,
    ROLE_EMPLOYEE,
    ROLE_CUSTOMER,
]

ADMIN_ROLE_CODES = {ROLE_SUPER_ADMIN, ROLE_OPERATIONS_ADMIN}
STAFF_ROLE_CODES = {
    ROLE_SUPER_ADMIN,
    ROLE_OPERATIONS_ADMIN,
    ROLE_WAREHOUSE_MANAGER,
    ROLE_LOGISTICS_MANAGER,
    ROLE_PROCUREMENT_MANAGER,
    ROLE_EMPLOYEE,
}

# Granular permission catalog: (codename, module, description)
PERMISSION_CATALOG: list[tuple[str, str, str]] = [
    # Users & RBAC
    ("users.view", "users", "View user accounts and profiles"),
    ("users.create", "users", "Create user accounts"),
    ("users.edit", "users", "Update user accounts and employee approvals"),
    ("roles.view", "rbac", "View roles and permissions"),
    ("roles.assign", "rbac", "Assign and revoke roles for users"),
    ("audit.view", "audit", "View immutable system audit logs"),
    ("settings.manage", "system", "Manage platform configuration and settings"),
    # Orders & Customers
    ("orders.view_own", "orders", "View own customer orders"),
    ("orders.create", "orders", "Create customer orders"),
    ("orders.view_all", "orders", "View all customer orders"),
    ("orders.manage", "orders", "Edit, confirm, and cancel eligible orders"),
    # Shipments & Logistics
    ("shipments.view_own", "shipments", "Track own shipments"),
    ("shipments.view_all", "shipments", "View all shipments and history"),
    ("shipments.manage", "shipments", "Create, update, and handle shipment exceptions"),
    ("shipments.assign", "shipments", "Assign delivery personnel to shipments"),
    ("routes.optimize", "logistics", "Run delivery route optimization"),
    # Inventory & Warehouses
    ("inventory.view", "inventory", "View stock levels and alerts"),
    ("inventory.transact", "inventory", "Record stock-in, stock-out, and adjustments"),
    ("inventory.transfer", "inventory", "Transfer stock between warehouses"),
    ("warehouses.manage", "warehouses", "Create and configure warehouses"),
    # Suppliers & Procurement
    ("suppliers.view", "suppliers", "View suppliers and scorecards"),
    ("suppliers.manage", "suppliers", "Create, update, and activate/deactivate suppliers"),
    ("procurement.manage", "procurement", "Manage purchase orders and deliveries"),
    # Analytics & AI
    ("analytics.view", "analytics", "View operational dashboards and analytics"),
    ("ai.view", "ai", "Access AI predictions and optimization recommendations"),
    ("support.create", "support", "Submit support requests and complaints"),
]

# Role definitions mapped to permission codenames
ROLE_DEFINITIONS: dict[str, dict] = {
    ROLE_SUPER_ADMIN: {
        "name": "Super Admin",
        "description": "Complete system access across users, roles, settings, audit logs, and all operational modules.",
        "permissions": [p[0] for p in PERMISSION_CATALOG],
    },
    ROLE_OPERATIONS_ADMIN: {
        "name": "Operations Admin",
        "description": "Manages end-to-end operational workflows, employees, orders, inventory, shipments, and analytics.",
        "permissions": [
            "users.view", "users.create", "users.edit", "roles.view", "audit.view",
            "orders.view_all", "orders.manage",
            "shipments.view_all", "shipments.manage", "shipments.assign", "routes.optimize",
            "inventory.view", "inventory.transact", "inventory.transfer", "warehouses.manage",
            "suppliers.view", "analytics.view", "ai.view",
        ],
    },
    ROLE_WAREHOUSE_MANAGER: {
        "name": "Warehouse Manager",
        "description": "Manages warehouses, monitors stock levels, executes stock transactions and transfers.",
        "permissions": [
            "inventory.view", "inventory.transact", "inventory.transfer", "warehouses.manage",
            "orders.view_all", "shipments.view_all", "analytics.view", "ai.view",
        ],
    },
    ROLE_LOGISTICS_MANAGER: {
        "name": "Logistics Manager",
        "description": "Manages shipments, delivery assignments, routing, and exception resolution.",
        "permissions": [
            "shipments.view_all", "shipments.manage", "shipments.assign", "routes.optimize",
            "orders.view_all", "inventory.view", "analytics.view", "ai.view",
        ],
    },
    ROLE_PROCUREMENT_MANAGER: {
        "name": "Procurement Manager",
        "description": "Manages suppliers, purchase orders, deliveries, and supplier scorecard evaluations.",
        "permissions": [
            "suppliers.view", "suppliers.manage", "procurement.manage",
            "inventory.view", "analytics.view", "ai.view",
        ],
    },
    ROLE_EMPLOYEE: {
        "name": "Employee",
        "description": "Performs assigned shipment and inventory operations from the employee workspace.",
        "permissions": [
            "orders.view_all", "shipments.view_all", "inventory.view", "inventory.transact",
        ],
    },
    ROLE_CUSTOMER: {
        "name": "Customer",
        "description": "Places orders, tracks own shipments, views delivery estimates, and raises support requests.",
        "permissions": [
            "orders.view_own", "orders.create", "shipments.view_own", "support.create",
        ],
    },
}
