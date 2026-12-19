"""Shared test data used by the API and website tests."""
from django.test import TestCase
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from news.models import Article, Newsletter, Publisher, Role, User

PASSWORD = "Str0ngPass!123"


def make_user(username, role):
    return User.objects.create_user(
        username=username,
        email=f"{username}@example.com",
        password=PASSWORD,
        role=role,
    )


class NewsTestCase(TestCase):
    """Creates one of each role, two publishers and some articles."""

    def setUp(self):
        self.reader = make_user("reader", Role.READER)
        self.other_reader = make_user("other_reader", Role.READER)
        self.journalist = make_user("journalist", Role.JOURNALIST)
        self.other_journalist = make_user("other_journalist",
                                          Role.JOURNALIST)
        self.editor = make_user("editor", Role.EDITOR)

        self.daily = Publisher.objects.create(name="Daily Planet")
        self.daily.journalists.add(self.journalist)
        self.daily.editors.add(self.editor)
        self.gazette = Publisher.objects.create(name="Gazette")
        self.gazette.journalists.add(self.other_journalist)

        # Approved articles
        self.daily_article = Article.objects.create(
            title="Daily story", content="Text", author=self.journalist,
            publisher=self.daily, approved=True,
        )
        self.gazette_article = Article.objects.create(
            title="Gazette story", content="Text",
            author=self.other_journalist, publisher=self.gazette,
            approved=True,
        )
        self.independent_article = Article.objects.create(
            title="Independent story", content="Text",
            author=self.other_journalist, approved=True,
        )
        # Waiting for approval
        self.pending_article = Article.objects.create(
            title="Pending story", content="Text", author=self.journalist,
        )

        self.newsletter = Newsletter.objects.create(
            title="Weekly round-up", author=self.journalist
        )
        self.newsletter.articles.add(self.daily_article)

    def api_client(self, user=None):
        """An API client logged in with the user's token (or anonymous)."""
        client = APIClient()
        if user is not None:
            token, _ = Token.objects.get_or_create(user=user)
            client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
        return client
