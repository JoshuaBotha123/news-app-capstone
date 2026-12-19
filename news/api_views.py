"""RESTful API views (Django REST Framework)."""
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
    """Articles a user may see: approved ones, plus their own drafts.

    Editors can see everything so they can review submissions.
    """
    articles = Article.objects.select_related("author", "publisher",
                                              "approved_by")
    if user.is_editor:
        return articles
    return articles.filter(Q(approved=True) | Q(author=user))


class ArticleViewSet(viewsets.ModelViewSet):
    """
    GET    /api/articles/             approved articles
    GET    /api/articles/subscribed/  articles from a reader's subscriptions
    GET    /api/articles/pending/     articles waiting for approval (editors)
    GET    /api/articles/<id>/        one article
    POST   /api/articles/             create (journalists)
    PUT    /api/articles/<id>/        update (editors, or the author)
    DELETE /api/articles/<id>/        delete (editors, or the author)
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
        """Approved articles from the reader's publishers and journalists."""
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
    """
    POST /api/approved/ - log an approved article (sent by the app's own
                          approval signal with the internal token).
    GET  /api/approved/ - list the log (editors).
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
