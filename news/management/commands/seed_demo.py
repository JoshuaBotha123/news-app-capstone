"""Create demo users, publishers, articles and a newsletter.

Usage: python manage.py seed_demo
All demo accounts use the password DemoPass123!
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from news.models import Article, Newsletter, Publisher, Role, User
from news.roles import create_role_groups

PASSWORD = "DemoPass123!"

USERS = [
    ("reader1", Role.READER, "Rita", "Reader"),
    ("journalist1", Role.JOURNALIST, "Jabu", "Mokoena"),
    ("journalist2", Role.JOURNALIST, "Sarah", "van Wyk"),
    ("editor1", Role.EDITOR, "Ed", "Itor"),
]

ARTICLES = [
    ("Local tech start-ups raise record funding",
     "Investors backed South African start-ups at a record pace this "
     "quarter, with fintech and AI leading the way.",
     "journalist1", "Tech Times", True),
    ("How AI is changing the classroom",
     "Teachers are using AI assistants to plan lessons and give faster "
     "feedback, but schools are still writing the rules.",
     "journalist1", "Tech Times", True),
    ("Springboks name squad for the end-of-year tour",
     "The coach has picked a mix of experience and new faces for the "
     "three-test tour.",
     "journalist2", "Sports Daily", True),
    ("Why I run before sunrise",
     "An independent column on early mornings, discipline and the quiet "
     "streets of Pretoria.",
     "journalist2", None, True),
    ("Draft: Load-shedding outlook for summer",
     "Waiting for an editor to check the figures before publishing.",
     "journalist1", "Tech Times", False),
]


class Command(BaseCommand):
    help = "Create demo data for The Daily Byte."

    @transaction.atomic
    def handle(self, *args, **options):
        create_role_groups()
        users = {}
        for username, role, first, last in USERS:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    "email": f"{username}@example.com", "role": role,
                    "first_name": first, "last_name": last,
                },
            )
            if created:
                user.set_password(PASSWORD)
                user.save()
            users[username] = user

        tech, _ = Publisher.objects.get_or_create(
            name="Tech Times",
            defaults={"description": "Technology news and analysis."},
        )
        sport, _ = Publisher.objects.get_or_create(
            name="Sports Daily",
            defaults={"description": "Rugby, cricket, running and more."},
        )
        tech.journalists.add(users["journalist1"])
        tech.editors.add(users["editor1"])
        sport.journalists.add(users["journalist2"])
        sport.editors.add(users["editor1"])
        publishers = {"Tech Times": tech, "Sports Daily": sport}

        approved = []
        for title, content, author, publisher, is_approved in ARTICLES:
            article, created = Article.objects.get_or_create(
                title=title,
                defaults={
                    "content": content, "author": users[author],
                    "publisher": publishers.get(publisher),
                },
            )
            if created and is_approved:
                # Set directly so seeding doesn't send emails.
                Article.objects.filter(pk=article.pk).update(
                    approved=True, approved_by=users["editor1"]
                )
                approved.append(article)

        newsletter, created = Newsletter.objects.get_or_create(
            title="The Weekly Byte",
            defaults={
                "description": "This week's best stories.",
                "author": users["journalist1"],
            },
        )
        if created:
            newsletter.articles.add(*approved[:3])

        reader = users["reader1"]
        reader.subscribed_publishers.add(tech)
        reader.subscribed_journalists.add(users["journalist2"])

        self.stdout.write(self.style.SUCCESS(
            "Demo data ready. Accounts: reader1, journalist1, journalist2, "
            f"editor1 (password {PASSWORD})"
        ))
