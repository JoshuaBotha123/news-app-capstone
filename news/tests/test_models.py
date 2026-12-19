"""Tests for roles, groups and the custom user fields."""
from django.core.exceptions import ValidationError

from news.models import Article, Role

from .helpers import NewsTestCase


class RoleGroupTests(NewsTestCase):
    def test_users_are_put_in_their_role_group(self):
        self.assertEqual(
            list(self.reader.groups.values_list("name", flat=True)),
            ["Readers"],
        )
        self.assertTrue(self.journalist.groups.filter(
            name="Journalists").exists())
        self.assertTrue(self.editor.groups.filter(name="Editors").exists())

    def test_group_permissions_match_the_roles(self):
        self.assertTrue(self.reader.has_perm("news.view_article"))
        self.assertFalse(self.reader.has_perm("news.add_article"))
        self.assertFalse(self.reader.has_perm("news.change_article"))

        self.assertTrue(self.journalist.has_perm("news.add_article"))
        self.assertTrue(self.journalist.has_perm("news.delete_newsletter"))
        self.assertFalse(self.journalist.has_perm("news.approve_article"))

        self.assertTrue(self.editor.has_perm("news.approve_article"))
        self.assertTrue(self.editor.has_perm("news.delete_article"))
        self.assertFalse(self.editor.has_perm("news.add_article"))

    def test_changing_role_moves_user_to_new_group(self):
        self.reader.role = Role.JOURNALIST
        self.reader.save()
        names = list(self.reader.groups.values_list("name", flat=True))
        self.assertEqual(names, ["Journalists"])


class RoleFieldTests(NewsTestCase):
    def test_reader_fields_are_none_for_journalists(self):
        self.assertIsNone(self.journalist.publisher_subscriptions)
        self.assertIsNone(self.journalist.journalist_subscriptions)

    def test_journalist_fields_are_none_for_readers(self):
        self.assertIsNone(self.reader.independent_articles)
        self.assertIsNone(self.reader.independent_newsletters)

    def test_journalist_independent_articles(self):
        independent = self.other_journalist.independent_articles
        self.assertEqual(list(independent), [self.independent_article])

    def test_subscriptions_cleared_when_reader_becomes_journalist(self):
        self.reader.subscribed_publishers.add(self.daily)
        self.reader.role = Role.JOURNALIST
        self.reader.save()
        self.assertFalse(self.reader.subscribed_publishers.exists())


class ArticleModelTests(NewsTestCase):
    def test_author_must_work_for_publisher(self):
        article = Article(
            title="Wrong publisher", content="x", author=self.journalist,
            publisher=self.gazette,
        )
        with self.assertRaises(ValidationError):
            article.full_clean()

    def test_source_names_publisher_or_independent(self):
        self.assertEqual(self.daily_article.source, "Daily Planet")
        self.assertEqual(self.independent_article.source, "Independent")
