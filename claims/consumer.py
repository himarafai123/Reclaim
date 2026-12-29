from channels.generic.websocket import AsyncJsonWebsocketConsumer

from .services import threads


class Updates(AsyncJsonWebsocketConsumer):
    """Only broadcast refresh hints. Every message read checks the current session."""

    async def connect(self):
        user = self.scope["user"]
        pk = self.scope["url_route"]["kwargs"]["pk"]
        if not user.is_authenticated or not await threads(user).filter(pk=pk).aexists():
            await self.close(code=4403)
            return
        self.room = f"chat.{pk}"
        await self.channel_layer.group_add(self.room, self.channel_name)
        await self.accept()

    async def changed(self, event):
        await self.send_json({"refresh": True})

    async def receive(self, text_data=None, bytes_data=None):
        await self.close(code=4403)

    async def disconnect(self, code):
        if hasattr(self, "room"):
            await self.channel_layer.group_discard(self.room, self.channel_name)
