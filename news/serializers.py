"""DRF serializers for Article, User, Newsletter and Publisher."""
from rest_framework import serializers

from .models import ApprovedArticleLog, Article, Newsletter, Publisher, User


class UserSerializer(serializers.ModelSerializer):
    """Public view of a user. Reader-only fields are None for other roles."""

    subscribed_publishers = serializers.SerializerMethodField()
    subscribed_journalists = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id", "username", "first_name", "last_name", "role",
            "subscribed_publishers", "subscribed_journalists",
        ]

    def get_subscribed_publishers(self, user):
        subscriptions = user.publisher_subscriptions
        if subscriptions is None:
            return None
        return [publisher.id for publisher in subscriptions]

    def get_subscribed_journalists(self, user):
        subscriptions = user.journalist_subscriptions
        if subscriptions is None:
            return None
        return [journalist.id for journalist in subscriptions]


class PublisherSerializer(serializers.ModelSerializer):
    editors = serializers.StringRelatedField(many=True, read_only=True)
    journalists = serializers.StringRelatedField(many=True, read_only=True)

    class Meta:
        model = Publisher
        fields = ["id", "name", "description", "editors", "journalists"]


class ArticleSerializer(serializers.ModelSerializer):
    # The author is always the logged-in journalist, and approval can only
    # happen through the approve endpoint, so these are read-only.
    author = serializers.ReadOnlyField(source="author.username")
    author_id = serializers.ReadOnlyField(source="author.id")
    approved_by = serializers.ReadOnlyField(source="approved_by.username")
    publisher = serializers.PrimaryKeyRelatedField(
        queryset=Publisher.objects.all(), required=False, allow_null=True
    )
    source = serializers.ReadOnlyField()

    class Meta:
        model = Article
        fields = [
            "id", "title", "content", "author", "author_id", "publisher",
            "source", "approved", "approved_by", "approved_at",
            "created_at", "updated_at",
        ]
        read_only_fields = ["approved", "approved_at", "created_at",
                            "updated_at"]

    def validate(self, data):
        """A journalist can only publish for a publisher they work for."""
        publisher = data.get("publisher")
        request = self.context.get("request")
        author = self.instance.author if self.instance else request.user
        if publisher and not publisher.journalists.filter(
            pk=author.pk
        ).exists():
            raise serializers.ValidationError(
                {"publisher": "You are not a journalist for this publisher."}
            )
        return data


class NewsletterSerializer(serializers.ModelSerializer):
    author = serializers.ReadOnlyField(source="author.username")
    articles = serializers.PrimaryKeyRelatedField(
        queryset=Article.objects.filter(approved=True),
        many=True,
        required=False,
    )

    class Meta:
        model = Newsletter
        fields = ["id", "title", "description", "author", "articles",
                  "created_at"]


class ApprovedArticleLogSerializer(serializers.ModelSerializer):
    article_id = serializers.PrimaryKeyRelatedField(
        source="article", queryset=Article.objects.filter(approved=True)
    )

    class Meta:
        model = ApprovedArticleLog
        fields = ["id", "article_id", "title", "source", "received_at"]
