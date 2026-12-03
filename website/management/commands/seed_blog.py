from datetime import timedelta
from pathlib import Path

from django.core.files import File
from django.core.management.base import BaseCommand
from django.utils import timezone

from website.models import BlogAuthor, BlogCategory, BlogPost, BlogTag

STATIC_IMAGES_DIR = Path(__file__).resolve().parents[2] / "static" / "images"

CATEGORIES = [
    {"name": "Machine Guides", "description": "How our lines are built and how to run them well.", "order": 1},
    {"name": "Industry Insights", "description": "What is changing in packaging, sector by sector.", "order": 2},
    {"name": "Maintenance", "description": "Keeping a line healthy between service visits.", "order": 3},
]

AUTHORS = [
    {
        "name": "Suresh Raj",
        "role": "Founder & Chief Engineer",
        "bio": (
            "Three decades on the factory floor designing gluing and cartoning lines for food, "
            "pharma, and cosmetics manufacturers across India."
        ),
    },
    {
        "name": "Glupac Engineering Desk",
        "role": "Applications Team",
        "bio": (
            "The team that commissions Glupac machines on customer sites and writes up what it learns."
        ),
    },
]

POSTS = [
    {
        "title": "Choosing Between a Cartoning Machine and a Cartonator",
        "category": "Machine Guides",
        "author": "Suresh Raj",
        "tags": ["Cartoning", "Buying Guide", "Automation"],
        "excerpt": (
            "Both machines close cartons, but they solve different problems. Here is how we help "
            "customers pick the right one for their throughput and carton mix."
        ),
        "image": "machine1.png",
        "featured": True,
        "days_ago": 2,
        "content": """
<p>Teams often arrive with the same opening question: do we need a cartoning machine or a cartonator?
Both will close a carton reliably. The difference is what else they are asked to do on the line.</p>
<h2>Start with your carton mix</h2>
<p>A cartoning machine shines when the carton size is stable and the run lengths are long. Changeovers
are quick, but they are still changeovers. If you run two or three SKUs week after week, this is the
machine that gives you the lowest cost per carton.</p>
<p>A cartonator earns its place when the carton mix is wide. It handles a broader range of blank sizes
without tooling swaps, which matters when you are packing a dozen variants across one shift.</p>
<h2>Then look at throughput</h2>
<ul>
  <li><strong>Up to 60 cartons/min</strong> — a semi-automatic cartoning line is usually enough.</li>
  <li><strong>60 to 150 cartons/min</strong> — a fully automatic cartoning machine with servo feed.</li>
  <li><strong>Mixed SKUs, moderate speed</strong> — a cartonator, every time.</li>
</ul>
<h2>Do not forget the upstream feed</h2>
<p>The machine is rarely the bottleneck. Product presentation is. Before specifying anything, we ask for
a video of the product arriving at the infeed. Loose sachets, unstable pouches, and variable fill
heights change the answer more than the carton specification does.</p>
<blockquote>The cheapest machine is the one that never starves and never jams.</blockquote>
<h2>What we need from you to quote</h2>
<ol>
  <li>Carton drawings with blank dimensions and board GSM.</li>
  <li>Target cartons per minute, and the shift pattern behind it.</li>
  <li>A sample of the product, or at least its weight and dimensions.</li>
</ol>
<p>Send those three things and we can usually come back with a recommendation and a layout the same week.</p>
""",
    },
    {
        "title": "Five Hot-Melt Glue Faults and How to Clear Them",
        "category": "Maintenance",
        "author": "Glupac Engineering Desk",
        "tags": ["Hot Melt", "Maintenance", "Troubleshooting"],
        "excerpt": (
            "Stringing, cold seals, and blocked nozzles account for most of the glue calls we take. "
            "Nearly all of them come down to temperature, pressure, or filtration."
        ),
        "image": "machine2.png",
        "featured": False,
        "days_ago": 9,
        "content": """
<p>Across the service calls we log in a year, five faults come up again and again. None of them need a
technician on site if your operators know what to look for.</p>
<h2>1. Stringing between glue points</h2>
<p>Almost always the adhesive is running too hot or the gun is opening too early. Drop the tank by 5&deg;C
and check the open time against the compression station. Stringing that survives both is usually a worn
nozzle seat.</p>
<h2>2. Seals that peel open cleanly</h2>
<p>A clean peel means the glue cooled before compression. Either the adhesive is too cold, or the gap
between gluing and compression is too long for your line speed. Shorten the gap first — it is free.</p>
<h2>3. Blocked nozzles</h2>
<p>Char in the tank is the usual cause. Hot melt degrades if it sits above working temperature for hours,
so set the standby temperature 40&deg;C below run temperature and let it ramp when the line starts.</p>
<h2>4. Inconsistent bead length</h2>
<p>Check tank pressure before you blame the pattern controller. Any drop in air supply shows up as a
shortened bead at the end of the pattern.</p>
<h2>5. Glue on the outside of the carton</h2>
<p>Nozzle height. Set it to 3 to 5&nbsp;mm from the board and re-check after every tooling change.</p>
<h2>A weekly routine that prevents most of this</h2>
<ul>
  <li>Purge the tank and change the in-line filter.</li>
  <li>Wipe the nozzle faces with a brass brush while hot — never steel.</li>
  <li>Log the tank and hose temperatures so drift is visible over weeks.</li>
</ul>
<p>If a fault survives all of that, send us the temperature log and a photo of the glue pattern and we
will work through it with you.</p>
""",
    },
    {
        "title": "What Pharma Packaging Audits Actually Check",
        "category": "Industry Insights",
        "author": "Suresh Raj",
        "tags": ["Pharma", "Compliance", "Automation"],
        "excerpt": (
            "Pharmaceutical customers bring the strictest documentation requirements we see. "
            "Here is what auditors look for on an automated cartoning line."
        ),
        "image": "industries/pharma.jpg",
        "featured": False,
        "days_ago": 18,
        "content": """
<p>When we commission a line for a pharmaceutical manufacturer, the machine is the easy part. The
documentation around it is what takes the time.</p>
<h2>Traceability of the carton</h2>
<p>Auditors want to know that the carton leaving the machine matches the batch record. In practice that
means a print-and-apply or inline coder, a vision check, and a reject path that cannot be bypassed by
an operator.</p>
<h2>A reject path that is genuinely locked</h2>
<p>A reject bin with a lid and a key is not a nice-to-have. If an operator can return a rejected carton
to the line without a logged intervention, the control is not a control.</p>
<h2>Change control on recipes</h2>
<p>Every carton size, glue pattern, and speed setting stored on the PLC counts as a recipe. Those need
versioning and role-based access — operators run them, supervisors change them.</p>
<h2>Cleanability</h2>
<p>Stainless frames, no horizontal ledges above the product zone, and tool-free guard removal. We design
for this from the layout stage because retrofitting it is expensive.</p>
<p>If you are preparing for an audit on an existing Glupac line, talk to us early. Most of what auditors
ask for can be added without replacing the machine.</p>
""",
    },
    {
        "title": "Reading a Packaging Line Layout Before You Sign It",
        "category": "Machine Guides",
        "author": "Glupac Engineering Desk",
        "tags": ["Buying Guide", "Line Design"],
        "excerpt": (
            "A layout drawing tells you more than the machine spec sheet. These are the five things "
            "we check on every drawing before a customer commits."
        ),
        "image": "factory.png",
        "featured": False,
        "days_ago": 31,
        "content": """
<p>A layout is a promise about how your floor will work for the next decade. It deserves half an hour of
careful reading.</p>
<h2>1. Operator positions</h2>
<p>Mark where a person has to stand during a normal shift. If two operators cross paths to reach the
infeed and the reject bin, the layout will cost you output every day.</p>
<h2>2. Accumulation before and after</h2>
<p>Every machine stops sometimes. Without accumulation on both sides, one stop becomes a line stop. We
look for at least 30 seconds of buffer either side.</p>
<h2>3. Service access</h2>
<p>Can a technician open the main panel and pull the glue unit without moving a conveyor? If not, every
service visit gets longer and more expensive.</p>
<h2>4. Material flow for consumables</h2>
<p>Carton blanks and glue have to reach the machine on a pallet truck. Trace that route on the drawing.</p>
<h2>5. The utilities list</h2>
<p>Compressed air volume at the machine, not at the compressor. Power phases and load. Extraction, if the
adhesive needs it. These are the details that turn into site-work surprises.</p>
<p>Send us a drawing and we will mark it up with you — we would rather fix it on paper.</p>
""",
    },
    {
        "title": "Why Food Brands Are Moving to Glue-Only Cartons",
        "category": "Industry Insights",
        "author": "Suresh Raj",
        "tags": ["Food", "Sustainability", "Cartoning"],
        "excerpt": (
            "Tuck-in flaps are giving way to glued closures across snack and confectionery packaging. "
            "The reason is part machine, part recyclability."
        ),
        "image": "industries/food.jpg",
        "featured": False,
        "days_ago": 44,
        "content": """
<p>Walk a snack food aisle and you can watch a quiet change in carton design: fewer tuck-in flaps, more
glued closures.</p>
<h2>The recyclability argument</h2>
<p>A mono-material carton closed with hot melt goes into the paper stream intact. Replace the glue with a
plastic window or a tape closure and the recycling story gets complicated.</p>
<h2>The machine argument</h2>
<p>Glued closures are also faster and more forgiving. A tuck-in flap needs the board to behave; a glue
line does not care nearly as much about grain direction or board memory.</p>
<h2>What changes on the line</h2>
<ul>
  <li>You need a glue unit with pattern control, not just an on/off gun.</li>
  <li>Compression time becomes a design parameter, not an afterthought.</li>
  <li>Board specification matters more — coated boards need the right adhesive grade.</li>
</ul>
<h2>Getting the adhesive right</h2>
<p>Most of our food customers settle on an EVA hot melt for ambient packs and a metallocene grade where
the carton sees a chiller. Test both with your actual board before you standardise.</p>
<p>We keep sample boards and adhesive grades at our workshop — send cartons and we will run them.</p>
""",
    },
    {
        "title": "Commissioning Week: What To Expect On Site",
        "category": "Maintenance",
        "author": "Glupac Engineering Desk",
        "tags": ["Commissioning", "Training"],
        "excerpt": (
            "A walk through the five days we spend on your floor installing a line, and what we need "
            "ready before our engineers arrive."
        ),
        "image": "about/machine-1.jpg",
        "featured": False,
        "days_ago": 58,
        "content": """
<p>Commissioning goes smoothly when the site is ready. Here is the week as we normally run it.</p>
<h2>Day 1 — Placement and services</h2>
<p>Machine positioned, levelled, and anchored. Power and air connected by your contractor, witnessed by
our engineer.</p>
<h2>Day 2 — Dry running</h2>
<p>Empty cycles, guard interlocks, emergency stops, and conveyor handovers. No product, no glue.</p>
<h2>Day 3 — Glue and first cartons</h2>
<p>Adhesive loaded, temperatures stabilised, first cartons run and pull-tested. Expect to scrap a few
hundred blanks on this day — budget for it.</p>
<h2>Day 4 — Speed and stability</h2>
<p>We walk the line up to rated speed and hold it, looking for the first thing to drift.</p>
<h2>Day 5 — Operator training and handover</h2>
<p>Two sessions so both shifts are covered, plus the maintenance walk-through and the documentation pack.</p>
<h2>What we need from you beforehand</h2>
<ul>
  <li>Floor marked and clear, with services terminated within two metres of the machine.</li>
  <li>At least 2,000 production cartons and a pallet of product.</li>
  <li>The operators who will actually run the line, free for day five.</li>
</ul>
<p>Get those three right and most commissionings finish early.</p>
""",
    },
]


class Command(BaseCommand):
    help = "Seed demo blog categories, authors, tags, and posts"

    def add_arguments(self, parser):
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Delete existing blog posts (and their cover images) before seeding",
        )

    def handle(self, *args, **options):
        if options["clear"]:
            for post in BlogPost.objects.all():
                if post.cover_image:
                    post.cover_image.delete(save=False)
            BlogPost.objects.all().delete()

        categories = {}
        for data in CATEGORIES:
            category, _ = BlogCategory.objects.get_or_create(
                name=data["name"],
                defaults={"description": data["description"], "order": data["order"]},
            )
            categories[data["name"]] = category

        authors = {}
        for data in AUTHORS:
            author, _ = BlogAuthor.objects.get_or_create(
                name=data["name"],
                defaults={"role": data["role"], "bio": data["bio"]},
            )
            authors[data["name"]] = author

        now = timezone.now()
        seeded = 0
        missing_images = []

        for data in POSTS:
            post, was_created = BlogPost.objects.get_or_create(
                title=data["title"],
                defaults={
                    "category": categories.get(data["category"]),
                    "author": authors.get(data["author"]),
                    "excerpt": data["excerpt"],
                    "content": data["content"].strip(),
                    "status": BlogPost.Status.PUBLISHED,
                    "published_at": now - timedelta(days=data["days_ago"]),
                    "is_featured": data["featured"],
                },
            )
            if not was_created:
                # Reason: never overwrite a post an editor has already touched.
                continue

            post.tags.set(
                BlogTag.objects.get_or_create(name=tag_name)[0] for tag_name in data["tags"]
            )

            image_path = STATIC_IMAGES_DIR / data["image"]
            if image_path.exists():
                with image_path.open("rb") as image_file:
                    post.cover_image.save(
                        f"{post.slug}.png", File(image_file), save=False
                    )
                post.cover_image_alt = post.title
                post.save(update_fields=["cover_image", "cover_image_alt", "updated_at"])
            else:
                missing_images.append(data["image"])

            seeded += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {seeded} blog post(s), "
                f"{len(categories)} category(s), {len(authors)} author(s)."
            )
        )
        if missing_images:
            self.stdout.write(
                self.style.WARNING(
                    f"Missing static cover images, posts created without one: {', '.join(missing_images)}"
                )
            )
