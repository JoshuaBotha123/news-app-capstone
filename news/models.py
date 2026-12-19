"""Database models for the news application.

Tables are normalised (third normal form):

* each fact is stored once (e.g. a publisher's name lives only in
  :class:`Publisher`),
* many-to-many links (subscriptions, publisher staff, newsletter articles)
  use their own join tables instead of repeated columns.
"""
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class Role(models.TextChoices):
    """The three roles a user can have."""

    READER = "reader", "Reader"
    JOURNALIST = "journalist", "Journalist"
    EDITOR = "editor", "Editor"


class User(AbstractUser):
    """Custom user with a role. The role decides which group the user is in.

    Reader-only fields: subscriptions to publishers and journalists.
    Journalist-only data: independent articles and newsletters, reached
    through the reverse relations on Article.author and Newsletter.author.
    """

    role = models.CharField(
        max_length=20, choices=Role.choices, default=Role.READER
    )
    email = models.EmailField(unique=True)

    # Reader fields (cleared for every other role, see news/signals.py)
    subscribed_publishers = models.ManyToManyField(
        "Publisher", blank=True, related_name="subscribers"
    )
    subscribed_journalists = models.ManyToManyField(
        "self",
        blank=True,
        symmetrical=False,
        related_name="followers",
        limit_choices_to={"role": Role.JOURNALIST},
    )

    @property
    def is_reader(self):
        return self.role == Role.READER

    @property
    def is_journalist(self):
        return self.role == Role.JOURNALIST

    @property
    def is_editor(self):
        return self.role == Role.EDITOR

    @property
    def independent_articles(self):
        """Independent articles, or None if the user isn't a journalist."""
        if not self.is_journalist:
            return None
        return self.articles.filter(publisher__isnull=True)

    @property
    def independent_newsletters(self):
        """Newsletters this journalist wrote, or None if not a journalist."""
        if not self.is_journalist:
            return None
        return self.newsletters.all()

    @property
    def publisher_subscriptions(self):
        """Publishers a reader follows, or None for other roles."""
        if not self.is_reader:
            return None
        return self.subscribed_publishers.all()

    @property
    def journalist_subscriptions(self):
        """Journalists a reader follows, or None for other roles."""
        if not self.is_reader:
            return None
        return self.subscribed_journalists.all()

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"


class Publisher(models.Model):
    """A publication with its own editors and journalists."""

    name = models.CharField(max_length=150, unique=True)
    description = models.TextField(blank=True)
    editors = models.ManyToManyField(
        User,
        blank=True,
        related_name="editor_of",
        limit_choices_to={"role": Role.EDITOR},
    )
    journalists = models.ManyToManyField(
        User,
        blank=True,
        related_name="journalist_for",
        limit_choices_to={"role": Role.JOURNALIST},
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Article(models.Model):
    """A news article written by a journalist.

    With a publisher it is publisher content; without one it is an
    independent article. It must be approved by an editor before readers
    can see it.
    """

    title = models.CharField(max_length=200)
    content = models.TextField()
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="articles",
        limit_choices_to={"role": Role.JOURNALIST},
    )
    publisher = models.ForeignKey(
        Publisher,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="articles",
    )
    approved = models.BooleanField(default=False)
    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_articles",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        permissions = [("approve_article", "Can approve articles")]

    def clean(self):
        """Check that the author works for the chosen publisher.

        :raises django.core.exceptions.ValidationError: If the author is
            not one of the publisher's journalists.
        """
        if (
            self.publisher_id
            and self.author_id
            and not self.publisher.journalists.filter(
                pk=self.author_id
            ).exists()
        ):
            raise ValidationError(
                {"publisher": "The author doesn't write for this publisher."}
            )

    def approve(self, editor):
        """Mark the article as approved by an editor and save it.

        Saving triggers the approval signal, which emails subscribers and
        posts the article to ``/api/approved/``.

        :param editor: The editor approving the article.
        :type editor: news.models.User
        :returns: None
        """
        self.approved = True
        self.approved_by = editor
        self.approved_at = timezone.now()
        self.save()

    @property
    def source(self):
        """Publisher name, or 'Independent' for independent articles."""
        return self.publisher.name if self.publisher else "Independent"

    def __str__(self):
        return self.title


class Newsletter(models.Model):
    """A curated collection of articles."""

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    author = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="newsletters"
    )
    articles = models.ManyToManyField(
        Article, blank=True, related_name="newsletters"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class ApprovedArticleLog(models.Model):
    """Records each approved article received by POST /api/approved/.

    This simulates sharing approved articles with an external service.
    """

    article = models.ForeignKey(
        Article, on_delete=models.CASCADE, related_name="approval_logs"
    )
    title = models.CharField(max_length=200)
    source = models.CharField(max_length=150)
    received_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-received_at"]

    def __str__(self):
        return f"Approved: {self.title}"
