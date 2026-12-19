"""RESTful API views built with Django REST Framework.

All endpoints need token (or session) authentication. What each user can
do depends on their role; see :mod:`news.permissions`.
"""
from django.db.models import Q
from rest_framework import generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import ApprovedArticleLog, Article, Newsletter, Publisher
from .permissions import (
    HasInternalToken,
    IsEditor,
    IsReader,
    ModelRolePermission,
)
from .serializers import (
    ApprovedArticleLogSerializer,
    ArticleSerializer,
    NewsletterSerializer,
    PublisherSerializer,
    UserSerializer,
)


def visible_articles(user):
    """Return the articles a user is allowed to see.

    Everyone sees approved articles and their own drafts. Editors see
    everything so they can review submissions.

    :param user: The logged-in user.
    :type user: news.models.User
    :returns: The articles this user may view.
    :rtype: django.db.models.QuerySet
    """
    articles = Article.objects.select_related("author", "publisher",
                                              "approved_by")
    if user.is_editor:
        return articles
    return articles.filter(Q(approved=True) | Q(author=user))


class ArticleViewSet(viewsets.ModelViewSet):
    """Endpoints for articles.

    ::

        GET    /api/articles/              approved articles
        GET    /api/articles/subscribed/   a reader's subscriptions
        GET    /api/articles/pending/      waiting for approval (editors)
        GET    /api/articles/<id>/         one article
        POST   /api/articles/              create (journalists)
        PUT    /api/articles/<id>/         update (editors, or the author)
        DELETE /api/articles/<id>/         delete (editors, or the author)
        POST   /api/articles/<id>/approve/ approve (editors)
    """

    serializer_class = ArticleSerializer
    permission_classes = [ModelRolePermission]
    perm_model = "article"

    def get_queryset(self):
        articles = visible_articles(self.request.user)
        if self.action == "list":
            return articles.filter(approved=True)
        return articles

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

    @action(detail=False, permission_classes=[IsReader])
    def subscribed(self, request):
        """Approved articles from the reader's publishers and journalists.

        :param request: The API request from a reader.
        :returns: JSON list of articles.
        :rtype: rest_framework.response.Response
        """
        user = request.user
        articles = Article.objects.filter(approved=True).filter(
            Q(publisher__in=user.subscribed_publishers.all())
            | Q(author__in=user.subscribed_journalists.all())
        ).distinct()
        serializer = self.get_serializer(articles, many=True)
        return Response(serializer.data)

    @action(detail=False, permission_classes=[IsEditor])
    def pending(self, request):
        articles = Article.objects.filter(approved=False)
        serializer = self.get_serializer(articles, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=["post"], permission_classes=[IsEditor])
    def approve(self, request, pk=None):
        """Approve an article (editors only).

        :param request: The API request from an editor.
        :param int pk: The article's id.
        :returns: The approved article, or 400 if it was already approved.
        :rtype: rest_framework.response.Response
        """
        article = self.get_object()
        if article.approved:
            return Response(
                {"detail": "This article is already approved."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        article.approve(request.user)
        return Response(self.get_serializer(article).data)


class NewsletterViewSet(viewsets.ModelViewSet):
    """Readers view newsletters; journalists create them; journalists
    (their own) and editors update and delete them."""

    queryset = Newsletter.objects.select_related("author").prefetch_related(
        "articles"
    )
    serializer_class = NewsletterSerializer
    permission_classes = [ModelRolePermission]
    perm_model = "newsletter"

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)


class PublisherViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Publisher.objects.prefetch_related("editors", "journalists")
    serializer_class = PublisherSerializer
    permission_classes = [ModelRolePermission]
    perm_model = "publisher"


class CurrentUserView(generics.RetrieveAPIView):
    """GET /api/me/ - the logged-in user's profile and subscriptions."""

    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user


class ApprovedArticleView(APIView):
    """Log of approved articles.

    * ``POST /api/approved/`` stores an approved article. Only the app's
      own approval signal can do this, using the internal token.
    * ``GET /api/approved/`` lists the log (editors only).
    """

    def get_permissions(self):
        if self.request.method == "POST":
            return [HasInternalToken()]
        return [IsEditor()]

    def get(self, request):
        logs = ApprovedArticleLog.objects.select_related("article")
        return Response(ApprovedArticleLogSerializer(logs, many=True).data)

    def post(self, request):
        data = {
            "article_id": request.data.get("article_id"),
            "title": request.data.get("title"),
            "source": request.data.get("source"),
        }
        serializer = ApprovedArticleLogSerializer(data=data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
