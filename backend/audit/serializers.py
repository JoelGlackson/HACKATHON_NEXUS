from rest_framework import serializers

from .models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):
    actor_name = serializers.SerializerMethodField()

    class Meta:
        model = AuditLog
        fields = [
            "id",
            "actor",
            "actor_email",
            "actor_name",
            "action",
            "category",
            "resource_type",
            "resource_id",
            "summary",
            "metadata",
            "ip_address",
            "user_agent",
            "created_at",
        ]
        read_only_fields = fields

    def get_actor_name(self, obj: AuditLog) -> str:
        if obj.actor is not None:
            return obj.actor.full_name or obj.actor.email
        return obj.actor_email or "System / Anonymous"
