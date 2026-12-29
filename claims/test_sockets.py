from channels.testing import WebsocketCommunicator
from django.test import TransactionTestCase

from accounts.models import User
from reports.tests import listing

from .consumer import Updates
from .services import apply, transition


class ChatAccess(TransactionTestCase):
    def setUp(self):
        self.owner, self.applicant, self.stranger = [
            User.objects.create_user(n, email=n + "@example.org")
            for n in ["first", "second", "third"]
        ]
        report = listing(self.owner)
        self.claim = apply(self.applicant, report.pk, "Photo on strap")
        transition(self.owner, report.pk, "approve", self.claim.pk)

    async def connect_as(self, user):
        socket = WebsocketCommunicator(Updates.as_asgi(), "/")
        socket.scope.update(user=user, url_route={"kwargs": {"pk": self.claim.pk}})
        accepted, _ = await socket.connect()
        await socket.disconnect()
        return accepted

    async def test_stranger_refused(self):
        self.assertFalse(await self.connect_as(self.stranger))

    async def test_both_participants_allowed(self):
        self.assertTrue(await self.connect_as(self.owner))
        self.assertTrue(await self.connect_as(self.applicant))
