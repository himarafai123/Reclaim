
from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.timezone import localdate

from accounts.models import User
from reports.models import Report
from .seed_demo import EXAMPLES


class Command(BaseCommand):
    help = "Create fictional portfolio sample listings."

    @transaction.atomic
    def handle(self, *args, **options):
        user, new = User.objects.get_or_create(
            username="reclaim_examples",
            defaults={
                "email": "examples@example.invalid",
                "is_active": False,
            },
        )

        if new:
            user.set_unusable_password()
            user.save()

        if user.is_active or user.pending or user.has_usable_password():
            raise CommandError("Demo username is taken.")

        for index in reversed(range(len(EXAMPLES))):
            key, kind, title, category, colour, town, description = EXAMPLES[index]

            Report.objects.get_or_create(
                owner=user,
                sample=key,
                defaults=dict(
                    kind=kind,
                    title=title,
                    category=category,
                    colour=colour,
                    town=town,
                    description=description,
                    date=localdate() - timedelta(days=index // 2),
                    question="Sample listing",
                    handover="Sample listing",
                ),
            )

        self.stdout.write(
            self.style.SUCCESS("Portfolio sample listings ready.")
        )
