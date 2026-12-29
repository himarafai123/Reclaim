from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils.timezone import localdate

from accounts.models import User
from reports.models import Report

EXAMPLES = [
    (
        "backpack",
        "Lost",
        "Navy blue backpack",
        "Bags",
        "Navy",
        "Kandy",
        "A navy canvas backpack with a small front pocket, last seen near the railway station.",
    ),
    (
        "wallet",
        "Found",
        "Brown leather wallet",
        "Accessories",
        "Brown",
        "Colombo",
        "A slim folding wallet found on a bench near the park.",
    ),
    (
        "headphones",
        "Lost",
        "Wireless headphones",
        "Electronics",
        "Black",
        "Galle",
        "Black over-ear headphones with soft ear cushions.",
    ),
    (
        "dog",
        "Found",
        "Golden retriever",
        "Pets",
        "Gold",
        "Negombo",
        "A friendly dog wearing a collar was found near the beach.",
    ),
    (
        "glasses",
        "Found",
        "Round sunglasses",
        "Accessories",
        "Green",
        "Colombo",
        "Metal frames with dark green lenses.",
    ),
    (
        "airpods",
        "Lost",
        "White earbuds and case",
        "Electronics",
        "White",
        "Peradeniya",
        "Wireless earbuds with a white charging case.",
    ),
    (
        "camera",
        "Found",
        "Black DSLR camera",
        "Electronics",
        "Black",
        "Ella",
        "A camera and two lenses were left in a cafe.",
    ),
    (
        "watch",
        "Lost",
        "Leather strap watch",
        "Accessories",
        "Brown",
        "Matara",
        "An analogue watch with a dark leather strap.",
    ),
    (
        "book",
        "Lost",
        "Paperback novel",
        "Books",
        "Black",
        "Nuwara Eliya",
        "A small paperback with a handwritten note inside.",
    ),
    (
        "shoes",
        "Found",
        "Red running shoes",
        "Clothing",
        "Red",
        "Kandy",
        "A pair of red running shoes left by the track.",
    ),
    (
        "bag",
        "Lost",
        "Black shoulder bag",
        "Bags",
        "Black",
        "Jaffna",
        "A quilted black handbag with a chain strap.",
    ),
    (
        "phone",
        "Found",
        "White smartphone",
        "Electronics",
        "White",
        "Colombo",
        "A phone with a white front and a clear case.",
    ),
]


class Command(BaseCommand):
    help = "Populate development only with read-only example reports."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Local settings only.")
        user, new = User.objects.get_or_create(
            username="reclaim_examples",
            defaults={"email": "examples@example.invalid", "is_active": False},
        )
        if new:
            user.set_unusable_password()
            user.save()
        if user.is_active or user.pending or user.has_usable_password():
            raise CommandError("Demo username is taken.")
        for index in reversed(range(len(EXAMPLES))):
            key, kind, title, category, colour, town, description = EXAMPLES[index]
            Report.objects.update_or_create(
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
