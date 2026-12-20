import os

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import User
from audit.models import AuditLog
from audit.services import log_audit_event
from users.constants import (
    ROLE_CUSTOMER,
    ROLE_EMPLOYEE,
    ROLE_LOGISTICS_MANAGER,
    ROLE_OPERATIONS_ADMIN,
    ROLE_PROCUREMENT_MANAGER,
    ROLE_SUPER_ADMIN,
    ROLE_WAREHOUSE_MANAGER,
)
from users.models import EmployeeProfile, Role, UserRole


DEMO_ACCOUNTS = [
    {
        "email": "admin@nexus-demo.local",
        "full_name": "Elena Vance (Demo)",
        "company_name": "NEXUS Paper Distribution",
        "roles": [ROLE_SUPER_ADMIN],
        "is_staff": True,
        "is_superuser": True,
        "employee_code": "NX-0001",
        "department": "Executive Operations",
        "job_title": "Platform Super Admin",
    },
    {
        "email": "ops@nexus-demo.local",
        "full_name": "Marcus Chen (Demo)",
        "company_name": "NEXUS Paper Distribution",
        "roles": [ROLE_OPERATIONS_ADMIN],
        "is_staff": True,
        "employee_code": "NX-0012",
        "department": "Operations",
        "job_title": "Operations Admin",
    },
    {
        "email": "warehouse@nexus-demo.local",
        "full_name": "Priya Nair (Demo)",
        "company_name": "NEXUS Paper Distribution",
        "roles": [ROLE_WAREHOUSE_MANAGER],
        "employee_code": "NX-0104",
        "department": "Warehousing",
        "job_title": "Warehouse Manager",
    },
    {
        "email": "logistics@nexus-demo.local",
        "full_name": "David Brooks (Demo)",
        "company_name": "NEXUS Paper Distribution",
        "roles": [ROLE_LOGISTICS_MANAGER],
        "employee_code": "NX-0208",
        "department": "Fleet & Logistics",
        "job_title": "Logistics Manager",
    },
    {
        "email": "procurement@nexus-demo.local",
        "full_name": "Sofia Alvarez (Demo)",
        "company_name": "NEXUS Paper Distribution",
        "roles": [ROLE_PROCUREMENT_MANAGER],
        "employee_code": "NX-0301",
        "department": "Procurement",
        "job_title": "Procurement Manager",
    },
    {
        "email": "employee@nexus-demo.local",
        "full_name": "Liam O'Connor (Demo)",
        "company_name": "NEXUS Paper Distribution",
        "roles": [ROLE_EMPLOYEE, ROLE_CUSTOMER],
        "employee_code": "NX-0419",
        "department": "Fulfillment",
        "job_title": "Dispatch Specialist",
    },
    {
        "email": "customer@nexus-demo.local",
        "full_name": "Apex Printworks Ltd (Demo)",
        "company_name": "Apex Printworks Ltd",
        "roles": [ROLE_CUSTOMER],
    },
]


class Command(BaseCommand):
    help = "Seed clearly labeled demonstration user accounts (DEV ONLY — refuses to run when DEBUG=False)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--password",
            type=str,
            default=os.environ.get("NEXUS_DEMO_PASSWORD", "NexusDemo!2026"),
            help="Password assigned to all seeded demo accounts (dev only).",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("seed_demo is restricted to development mode (DEBUG=True).")

        call_command("seed_roles")
        demo_password = options["password"]
        created_count = 0

        for spec in DEMO_ACCOUNTS:
            user, created = User.objects.get_or_create(
                email=spec["email"],
                defaults={
                    "full_name": spec["full_name"],
                    "company_name": spec.get("company_name", ""),
                    "is_active": True,
                    "is_email_verified": True,
                    "is_staff": spec.get("is_staff", False),
                    "is_superuser": spec.get("is_superuser", False),
                    "is_demo_account": True,
                    "employee_approval_status": "approved" if spec.get("employee_code") else "none",
                },
            )
            if created:
                user.set_password(demo_password)
                user.save(update_fields=["password"])
                created_count += 1

            for role_code in spec["roles"]:
                role = Role.objects.get(code=role_code)
                UserRole.objects.get_or_create(user=user, role=role)

            if spec.get("employee_code"):
                EmployeeProfile.objects.get_or_create(
                    user=user,
                    defaults={
                        "employee_code": spec["employee_code"],
                        "department": spec.get("department", ""),
                        "job_title": spec.get("job_title", ""),
                    },
                )

        if created_count:
            log_audit_event(
                action="system.demo_seeded",
                category=AuditLog.Category.SYSTEM,
                actor_email="cli:seed_demo",
                resource_type="System",
                summary=f"Seeded {created_count} labeled demo accounts for local development",
                metadata={"created_count": created_count},
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Demo accounts ready ({created_count} created). "
                f"All demo emails end in @nexus-demo.local."
            )
        )
