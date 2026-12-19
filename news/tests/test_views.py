"""Tests for the website pages and their access control."""
from unittest.mock import patch

from django.core import mail
from django.urls import reverse

from news.models import Article, Role, User

from .helpers import PASSWORD, NewsTestCase


class PublicPageTests(NewsTestCase):
    def test_home_shows_only_approved_articles(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, "Daily story")
        self.assertNotContains(response, "Pending story")

    def test_unapproved_article_is_hidden_from_public(self):
        response = self.client.get(
            reverse("article_detail", args=[self.pending_article.pk])
        )
        self.assertEqual(response.status_code, 404)

    def test_public_pages_load(self):
        for name, args in [
            ("publisher_list", []), ("publisher_detail", [self.daily.pk]),
            ("journalist_detail", [self.journalist.pk]),
            ("newsletter_list", []),
            ("newsletter_detail", [self.newsletter.pk]),
            ("login", []), ("register", []),
        ]:
            response = self.client.get(reverse(name, args=args))
            self.assertEqual(response.status_code, 200, name)


class RegistrationTests(NewsTestCase):
    def test_register_as_journalist(self):
        self.client.post(reverse("register"), {
            "username": "newbie", "email": "newbie@example.com",
            "role": Role.JOURNALIST,
            "password1": PASSWORD, "password2": PASSWORD,
        })
        user = User.objects.get(username="newbie")
        self.assertEqual(user.role, Role.JOURNALIST)
        self.assertTrue(user.groups.filter(name="Journalists").exists())

    def test_cannot_self_register_as_editor(self):
        response = self.client.post(reverse("register"), {
            "username": "sneaky", "email": "sneaky@example.com",
            "role": Role.EDITOR,
            "password1": PASSWORD, "password2": PASSWORD,
        })
        self.assertEqual(response.status_code, 200)  # form shown again
        self.assertFalse(User.objects.filter(username="sneaky").exists())


class EditorViewTests(NewsTestCase):
    def test_review_queue_is_editors_only(self):
        self.client.force_login(self.reader)
        self.assertEqual(self.client.get(reverse("review_queue")).status_code,
                         403)
        self.client.force_login(self.editor)
        response = self.client.get(reverse("review_queue"))
        self.assertContains(response, "Pending story")

    @patch("news.services.requests.post")
    def test_editor_approves_from_website(self, mock_post):
        self.reader.subscribed_journalists.add(self.journalist)
        self.client.force_login(self.editor)
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(
                reverse("article_approve", args=[self.pending_article.pk])
            )
        self.pending_article.refresh_from_db()
        self.assertTrue(self.pending_article.approved)
        self.assertEqual(len(mail.outbox), 1)
        mock_post.assert_called_once()

    def test_journalist_cannot_approve_from_website(self):
        self.client.force_login(self.journalist)
        response = self.client.post(
            reverse("article_approve", args=[self.pending_article.pk])
        )
        self.assertEqual(response.status_code, 403)


class JournalistViewTests(NewsTestCase):
    def test_journalist_writes_article(self):
        self.client.force_login(self.journalist)
        self.client.post(reverse("article_create"), {
            "title": "Written online", "content": "Body",
            "publisher": self.daily.pk,
        })
        article = Article.objects.get(title="Written online")
        self.assertFalse(article.approved)
        self.assertEqual(article.publisher, self.daily)

    def test_reader_cannot_write_article(self):
        self.client.force_login(self.reader)
        response = self.client.get(reverse("article_create"))
        self.assertEqual(response.status_code, 403)

    def test_journalist_cannot_edit_others_article(self):
        self.client.force_login(self.journalist)
        response = self.client.get(
            reverse("article_edit", args=[self.gazette_article.pk])
        )
        self.assertEqual(response.status_code, 403)


class ReaderViewTests(NewsTestCase):
    def test_subscribe_and_feed(self):
        self.client.force_login(self.reader)
        self.client.post(
            reverse("toggle_subscription", args=["publisher", self.gazette.pk])
        )
        self.assertTrue(self.reader.subscribed_publishers.filter(
            pk=self.gazette.pk).exists())
        response = self.client.get(reverse("my_feed"))
        self.assertContains(response, "Gazette story")
        self.assertNotContains(response, "Daily story")

    def test_unsubscribe(self):
        self.reader.subscribed_publishers.add(self.gazette)
        self.client.force_login(self.reader)
        self.client.post(
            reverse("toggle_subscription", args=["publisher", self.gazette.pk])
        )
        self.assertFalse(self.reader.subscribed_publishers.exists())

    def test_journalist_cannot_subscribe(self):
        self.client.force_login(self.journalist)
        response = self.client.post(
            reverse("toggle_subscription", args=["publisher", self.daily.pk])
        )
        self.assertEqual(response.status_code, 403)
