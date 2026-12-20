from django.core.management.base import BaseCommand
from django.db import transaction

from users.constants import PERMISSION_CATALOG, ROLE_DEFINITIONS
from users.models import Permission, Role


class Command(BaseCommand):
    help = "Seed canonical NEXUS RBAC permissions and 7 core roles."

    @transaction.atomic
    def handle(self, *args, **options):
        perm_map: dict[str, Permission] = {}
        created_perms = 0
        for codename, module, description in PERMISSION_CATALOG:
            perm, created = Permission.objects.update_or_create(
                codename=codename,
                defaults={"module": module, "description": description},
            )
            perm_map[codename] = perm
            if created:
                created_perms += 1

        created_roles = 0
        for code, info in ROLE_DEFINITIONS.items():
            role, created = Role.objects.update_or_create(
                code=code,
                defaults={
                    "name": info["name"],
                    "description": info["description"],
                    "is_system_role": True,
                },
            )
            role.permissions.set([perm_map[c] for c in info["permissions"] if c in perm_map])
            if created:
                created_roles += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"RBAC seed complete: {len(perm_map)} permissions ({created_perms} new), "
                f"{len(ROLE_DEFINITIONS)} roles ({created_roles} new)."
            )
        )
