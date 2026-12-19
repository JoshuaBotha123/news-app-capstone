"""Tests for the RESTful API: authentication, roles and subscriptions."""
from unittest.mock import patch

from django.core import mail
from django.test import override_settings
from rest_framework import status

from news.models import ApprovedArticleLog, Article, Newsletter

from .helpers import PASSWORD, NewsTestCase

ARTICLES = "/api/articles/"


class AuthenticationTests(NewsTestCase):
    def test_token_endpoint_returns_token(self):
        response = self.api_client().post(
            "/api/token/", {"username": "reader", "password": PASSWORD}
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("token", response.data)

    def test_token_endpoint_rejects_wrong_password(self):
        response = self.api_client().post(
            "/api/token/", {"username": "reader", "password": "wrong"}
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_anonymous_requests_are_rejected(self):
        response = self.api_client().get(ARTICLES)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_invalid_token_is_rejected(self):
        client = self.api_client()
        client.credentials(HTTP_AUTHORIZATION="Token not-a-real-token")
        self.assertEqual(
            client.get(ARTICLES).status_code, status.HTTP_401_UNAUTHORIZED
        )

    def test_me_endpoint_shows_role_and_none_fields(self):
        response = self.api_client(self.journalist).get("/api/me/")
        self.assertEqual(response.data["role"], "journalist")
        self.assertIsNone(response.data["subscribed_publishers"])


class ArticleListTests(NewsTestCase):
    def test_list_returns_only_approved_articles(self):
        for user in (self.reader, self.journalist, self.editor):
            response = self.api_client(user).get(ARTICLES)
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            titles = {item["title"] for item in response.data}
            self.assertEqual(titles, {
                "Daily story", "Gazette story", "Independent story",
            })

    def test_retrieve_single_article(self):
        response = self.api_client(self.reader).get(
            f"{ARTICLES}{self.daily_article.pk}/"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["title"], "Daily story")
        self.assertEqual(response.data["source"], "Daily Planet")

    def test_reader_cannot_see_unapproved_article(self):
        response = self.api_client(self.reader).get(
            f"{ARTICLES}{self.pending_article.pk}/"
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_author_and_editor_can_see_unapproved_article(self):
        url = f"{ARTICLES}{self.pending_article.pk}/"
        for user in (self.journalist, self.editor):
            response = self.api_client(user).get(url)
            self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_missing_article_gives_404(self):
        response = self.api_client(self.reader).get(f"{ARTICLES}99999/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class SubscribedArticlesTests(NewsTestCase):
    url = "/api/articles/subscribed/"

    def test_reader_gets_only_subscribed_publisher_articles(self):
        self.reader.subscribed_publishers.add(self.daily)
        response = self.api_client(self.reader).get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([a["title"] for a in response.data],
                         ["Daily story"])

    def test_reader_gets_subscribed_journalist_articles(self):
        # other_journalist wrote the Gazette story and the independent one
        self.reader.subscribed_journalists.add(self.other_journalist)
        response = self.api_client(self.reader).get(self.url)
        titles = {a["title"] for a in response.data}
        self.assertEqual(titles, {"Gazette story", "Independent story"})

    def test_unapproved_articles_are_never_in_subscriptions(self):
        self.reader.subscribed_journalists.add(self.journalist)
        response = self.api_client(self.reader).get(self.url)
        titles = {a["title"] for a in response.data}
        self.assertNotIn("Pending story", titles)
        self.assertEqual(titles, {"Daily story"})

    def test_no_duplicates_when_following_publisher_and_journalist(self):
        self.reader.subscribed_publishers.add(self.daily)
        self.reader.subscribed_journalists.add(self.journalist)
        response = self.api_client(self.reader).get(self.url)
        self.assertEqual(len(response.data), 1)

    def test_reader_with_no_subscriptions_gets_empty_list(self):
        response = self.api_client(self.other_reader).get(self.url)
        self.assertEqual(response.data, [])

    def test_only_readers_have_subscriptions(self):
        response = self.api_client(self.journalist).get(self.url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class ArticleWriteTests(NewsTestCase):
    def test_journalist_can_create_independent_article(self):
        response = self.api_client(self.journalist).post(
            ARTICLES, {"title": "New", "content": "Body"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        article = Article.objects.get(title="New")
        self.assertEqual(article.author, self.journalist)
        self.assertFalse(article.approved)

    def test_journalist_can_create_article_for_own_publisher(self):
        response = self.api_client(self.journalist).post(
            ARTICLES,
            {"title": "For Daily", "content": "Body",
             "publisher": self.daily.pk},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_journalist_cannot_publish_for_other_publisher(self):
        response = self.api_client(self.journalist).post(
            ARTICLES,
            {"title": "Sneaky", "content": "Body",
             "publisher": self.gazette.pk},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_journalist_cannot_approve_own_article_by_posting_approved(self):
        self.api_client(self.journalist).post(
            ARTICLES,
            {"title": "Self approved", "content": "x", "approved": True},
            format="json",
        )
        self.assertFalse(Article.objects.get(title="Self approved").approved)

    def test_invalid_article_gives_400(self):
        response = self.api_client(self.journalist).post(
            ARTICLES, {"title": ""}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_reader_cannot_create_article(self):
        response = self.api_client(self.reader).post(
            ARTICLES, {"title": "No", "content": "x"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_editor_cannot_create_article(self):
        response = self.api_client(self.editor).post(
            ARTICLES, {"title": "No", "content": "x"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_journalist_can_update_own_article(self):
        response = self.api_client(self.journalist).put(
            f"{ARTICLES}{self.pending_article.pk}/",
            {"title": "Updated", "content": "New text"}, format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.pending_article.refresh_from_db()
        self.assertEqual(self.pending_article.title, "Updated")

    def test_journalist_cannot_update_someone_elses_article(self):
        response = self.api_client(self.journalist).put(
            f"{ARTICLES}{self.gazette_article.pk}/",
            {"title": "Hacked", "content": "x"}, format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_editor_can_update_any_article(self):
        response = self.api_client(self.editor).put(
            f"{ARTICLES}{self.gazette_article.pk}/",
            {"title": "Edited", "content": "x",
             "publisher": self.gazette.pk},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_reader_cannot_update_or_delete(self):
        client = self.api_client(self.reader)
        url = f"{ARTICLES}{self.daily_article.pk}/"
        self.assertEqual(
            client.put(url, {"title": "x", "content": "x"},
                       format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(client.delete(url).status_code,
                         status.HTTP_403_FORBIDDEN)

    def test_editor_can_delete_article(self):
        response = self.api_client(self.editor).delete(
            f"{ARTICLES}{self.gazette_article.pk}/"
        )
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Article.objects.filter(
            pk=self.gazette_article.pk).exists())

    def test_journalist_can_delete_own_but_not_others(self):
        client = self.api_client(self.journalist)
        self.assertEqual(
            client.delete(f"{ARTICLES}{self.pending_article.pk}/").status_code,
            status.HTTP_204_NO_CONTENT,
        )
        self.assertEqual(
            client.delete(f"{ARTICLES}{self.gazette_article.pk}/").status_code,
            status.HTTP_403_FORBIDDEN,
        )


@override_settings(INTERNAL_API_TOKEN="test-token",
                   API_BASE_URL="http://testserver")
@patch("news.services.requests.post")
class ApprovalTests(NewsTestCase):
    def approve(self, user, article):
        with self.captureOnCommitCallbacks(execute=True):
            return self.api_client(user).post(
                f"{ARTICLES}{article.pk}/approve/"
            )

    def test_editor_can_approve(self, mock_post):
        response = self.approve(self.editor, self.pending_article)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.pending_article.refresh_from_db()
        self.assertTrue(self.pending_article.approved)
        self.assertEqual(self.pending_article.approved_by, self.editor)

    def test_journalist_cannot_approve(self, mock_post):
        response = self.approve(self.journalist, self.pending_article)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.pending_article.refresh_from_db()
        self.assertFalse(self.pending_article.approved)
        mock_post.assert_not_called()

    def test_reader_cannot_approve(self, mock_post):
        response = self.approve(self.reader, self.pending_article)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_approving_twice_gives_400(self, mock_post):
        response = self.approve(self.editor, self.daily_article)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_editor_sees_pending_list(self, mock_post):
        response = self.api_client(self.editor).get(f"{ARTICLES}pending/")
        self.assertEqual([a["title"] for a in response.data],
                         ["Pending story"])
        response = self.api_client(self.reader).get(f"{ARTICLES}pending/")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_signal_emails_subscribers(self, mock_post):
        # reader follows the publisher, other_reader follows the journalist
        self.pending_article.publisher = self.daily
        self.pending_article.save()
        self.reader.subscribed_publishers.add(self.daily)
        self.other_reader.subscribed_journalists.add(self.journalist)

        self.approve(self.editor, self.pending_article)

        recipients = sorted(m.to[0] for m in mail.outbox)
        self.assertEqual(recipients, [
            "other_reader@example.com", "reader@example.com",
        ])
        self.assertIn("Pending story", mail.outbox[0].subject)

    def test_signal_does_not_email_non_subscribers(self, mock_post):
        self.reader.subscribed_publishers.add(self.gazette)
        self.approve(self.editor, self.pending_article)
        self.assertEqual(len(mail.outbox), 0)

    def test_signal_posts_to_approved_endpoint(self, mock_post):
        self.approve(self.editor, self.pending_article)
        mock_post.assert_called_once()
        url = mock_post.call_args.args[0]
        kwargs = mock_post.call_args.kwargs
        self.assertEqual(url, "http://testserver/api/approved/")
        self.assertEqual(kwargs["json"]["article_id"],
                         self.pending_article.pk)
        self.assertEqual(kwargs["headers"]["X-Internal-Token"], "test-token")

    def test_signal_runs_only_once(self, mock_post):
        self.approve(self.editor, self.pending_article)
        # Editing an already-approved article must not notify again.
        with self.captureOnCommitCallbacks(execute=True):
            self.pending_article.title = "Edited later"
            self.pending_article.save()
        self.assertEqual(mock_post.call_count, 1)

    def test_approval_survives_api_being_down(self, mock_post):
        import requests
        mock_post.side_effect = requests.ConnectionError("down")
        with self.assertLogs("news.services", level="WARNING"):
            response = self.approve(self.editor, self.pending_article)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.pending_article.refresh_from_db()
        self.assertTrue(self.pending_article.approved)


@override_settings(INTERNAL_API_TOKEN="test-token")
class ApprovedEndpointTests(NewsTestCase):
    url = "/api/approved/"

    def payload(self):
        return {"article_id": self.daily_article.pk,
                "title": "Daily story", "source": "Daily Planet"}

    def test_post_with_internal_token_logs_article(self):
        response = self.api_client().post(
            self.url, self.payload(), format="json",
            HTTP_X_INTERNAL_TOKEN="test-token",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(ApprovedArticleLog.objects.count(), 1)

    def test_post_without_token_is_rejected(self):
        response = self.api_client(self.editor).post(
            self.url, self.payload(), format="json"
        )
        self.assertIn(response.status_code,
                      (status.HTTP_401_UNAUTHORIZED,
                       status.HTTP_403_FORBIDDEN))
        self.assertEqual(ApprovedArticleLog.objects.count(), 0)

    def test_cannot_log_unapproved_article(self):
        data = self.payload()
        data["article_id"] = self.pending_article.pk
        response = self.api_client().post(
            self.url, data, format="json", HTTP_X_INTERNAL_TOKEN="test-token"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_editors_can_read_the_log(self):
        ApprovedArticleLog.objects.create(
            article=self.daily_article, title="Daily story", source="Daily"
        )
        response = self.api_client(self.editor).get(self.url)
        self.assertEqual(len(response.data), 1)
        response = self.api_client(self.reader).get(self.url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    @patch("news.services.requests.post")
    def test_full_flow_signal_reaches_endpoint(self, mock_post):
        """Route the signal's POST into the test client to prove the
        approval ends up in the log."""
        client = self.api_client()

        def forward(url, json, headers, timeout):
            response = client.post(
                "/api/approved/", json, format="json",
                HTTP_X_INTERNAL_TOKEN=headers["X-Internal-Token"],
            )
            response.raise_for_status = lambda: None
            return response

        mock_post.side_effect = forward
        with self.captureOnCommitCallbacks(execute=True):
            self.pending_article.approve(self.editor)
        log = ApprovedArticleLog.objects.get()
        self.assertEqual(log.article, self.pending_article)


class NewsletterApiTests(NewsTestCase):
    url = "/api/newsletters/"

    def test_reader_can_list_and_view_newsletters(self):
        client = self.api_client(self.reader)
        response = client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data[0]["title"], "Weekly round-up")
        detail = client.get(f"{self.url}{self.newsletter.pk}/")
        self.assertEqual(detail.data["articles"], [self.daily_article.pk])

    def test_journalist_can_create_newsletter(self):
        response = self.api_client(self.journalist).post(
            self.url,
            {"title": "New letter", "description": "Best of the week",
             "articles": [self.daily_article.pk, self.gazette_article.pk]},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        newsletter = Newsletter.objects.get(title="New letter")
        self.assertEqual(newsletter.author, self.journalist)
        self.assertEqual(newsletter.articles.count(), 2)

    def test_newsletter_cannot_include_unapproved_article(self):
        response = self.api_client(self.journalist).post(
            self.url,
            {"title": "Bad", "articles": [self.pending_article.pk]},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_reader_cannot_create_newsletter(self):
        response = self.api_client(self.reader).post(
            self.url, {"title": "No"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_editor_can_update_and_delete_newsletter(self):
        client = self.api_client(self.editor)
        url = f"{self.url}{self.newsletter.pk}/"
        response = client.put(url, {"title": "Renamed", "articles": []},
                              format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(client.delete(url).status_code,
                         status.HTTP_204_NO_CONTENT)

    def test_journalist_cannot_change_others_newsletter(self):
        response = self.api_client(self.other_journalist).delete(
            f"{self.url}{self.newsletter.pk}/"
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class PublisherApiTests(NewsTestCase):
    def test_list_publishers(self):
        response = self.api_client(self.reader).get("/api/publishers/")
        names = [p["name"] for p in response.data]
        self.assertEqual(names, ["Daily Planet", "Gazette"])

    def test_publishers_are_read_only(self):
        response = self.api_client(self.editor).post(
            "/api/publishers/", {"name": "New"}, format="json"
        )
        # Refused either way: no permission (403) or no POST route (405).
        self.assertIn(response.status_code,
                      (status.HTTP_403_FORBIDDEN,
                       status.HTTP_405_METHOD_NOT_ALLOWED))
