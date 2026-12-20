"""Real-time WebSocket consumer for authorized shipment tracking updates."""
import json
from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.tokens import AccessToken

from users.constants import STAFF_ROLE_CODES

from .models import Shipment

User = get_user_model()


class ShipmentTrackingConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.tracking_id = self.scope["url_route"]["kwargs"]["tracking_id"]
        self.group_name = f"shipment_{self.tracking_id}"

        query_string = self.scope.get("query_string", b"").decode("utf-8")
        token = None
        for pair in query_string.split("&"):
            if pair.startswith("token="):
                token = pair.split("=", 1)[1]
                break

        user = await self._authenticate(token)
        if not user:
            await self.close(code=4401)
            return

        authorized = await self._is_authorized(user, self.tracking_id)
        if not authorized:
            await self.close(code=4403)
            return

        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def shipment_update(self, event):
        await self.send(text_data=json.dumps(event["payload"]))

    @database_sync_to_async
    def _authenticate(self, raw_token: str | None):
        if not raw_token:
            return None
        try:
            validated = AccessToken(raw_token)
            return User.objects.get(id=validated["user_id"], is_active=True)
        except Exception:
            return None

    @database_sync_to_async
    def _is_authorized(self, user, tracking_id: str) -> bool:
        shipment = Shipment.objects.select_related("customer__user").filter(tracking_id=tracking_id).first()
        if not shipment:
            return False
        if user.has_any_role(STAFF_ROLE_CODES):
            return True
        return shipment.customer.user_id == user.id
