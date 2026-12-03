from pathlib import Path

from django.core.files import File
from django.core.management.base import BaseCommand

from website.models import ClientLogo

STATIC_BRANDS_DIR = (
    Path(__file__).resolve().parents[2] / "static" / "images" / "brands"
)

# Mirrors the bundled default logos and the alt text they shipped with, so the
# admin list starts out matching what the home page already shows.
CLIENT_LOGOS_DATA = [
    {"name": "Haldiram's", "image": "brand-01.png", "order": 1},
    {"name": "Bikano", "image": "brand-02.png", "order": 2},
    {"name": "Bambino", "image": "brand-03.png", "order": 3},
    {"name": "Bansal", "image": "brand-04.png", "order": 4},
    {"name": "Bhujialalji", "image": "brand-05.png", "order": 5},
    {"name": "Karachi Bakery", "image": "brand-06.png", "order": 6},
    {"name": "Hungryy", "image": "brand-07.png", "order": 7},
    {"name": "Claret", "image": "brand-08.png", "order": 8},
    {"name": "Finolex Cables", "image": "brand-09.png", "order": 9},
    {"name": "Shantis", "image": "brand-10.png", "order": 10},
    {"name": "Radhee", "image": "brand-11.png", "order": 11},
    {"name": "JR", "image": "brand-12.png", "order": 12},
]


class Command(BaseCommand):
    help = "Seed the Esteemed Clients logos from the bundled static brand images"

    def add_arguments(self, parser):
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Delete existing client logos (and their uploaded files) before seeding",
        )

    def handle(self, *args, **options):
        if options["clear"]:
            for client_logo in ClientLogo.objects.all():
                if client_logo.logo:
                    client_logo.logo.delete(save=False)
            ClientLogo.objects.all().delete()

        seeded = 0
        skipped = []
        for data in CLIENT_LOGOS_DATA:
            logo_path = STATIC_BRANDS_DIR / data["image"]
            if not logo_path.exists():
                skipped.append(data["image"])
                continue

            client_logo, was_created = ClientLogo.objects.get_or_create(
                name=data["name"],
                defaults={"order": data["order"], "is_active": True},
            )
            if not was_created and client_logo.logo:
                # Reason: never overwrite a logo an editor has already uploaded.
                continue

            client_logo.order = data["order"]
            client_logo.is_active = True
            with logo_path.open("rb") as logo_file:
                client_logo.logo.save(data["image"], File(logo_file), save=False)
            client_logo.save()
            seeded += 1

        self.stdout.write(self.style.SUCCESS(f"Seeded {seeded} client logos."))
        if skipped:
            self.stdout.write(
                self.style.WARNING(f"Missing static files, skipped: {', '.join(skipped)}")
            )
