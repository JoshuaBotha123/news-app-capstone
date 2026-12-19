"""Website views for readers, journalists and editors."""
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, permission_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import ArticleForm, NewsletterForm, RegisterForm
from .models import Article, Newsletter, Publisher, Role, User


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _visible_articles(user):
    """Approved articles for everyone; editors see all; journalists see
    their own drafts too."""
    articles = Article.objects.select_related("author", "publisher")
    if user.is_authenticated and user.is_editor:
        return articles
    if user.is_authenticated and user.is_journalist:
        return articles.filter(Q(approved=True) | Q(author=user))
    return articles.filter(approved=True)


def _check_owner_or_editor(user, obj):
    """Journalists may only change their own work; editors may change any."""
    if not (user.is_editor or obj.author_id == user.id):
        raise PermissionDenied("You can only change your own work.")


# ---------------------------------------------------------------------------
# Public pages
# ---------------------------------------------------------------------------

def home(request):
    articles = Article.objects.filter(approved=True).select_related(
        "author", "publisher"
    )
    query = request.GET.get("q", "").strip()
    if query:
        articles = articles.filter(
            Q(title__icontains=query) | Q(content__icontains=query)
        )
    return render(request, "news/home.html", {
        "articles": articles, "query": query,
    })


def article_detail(request, pk):
    article = get_object_or_404(_visible_articles(request.user), pk=pk)
    return render(request, "news/article_detail.html", {"article": article})


def publisher_list(request):
    publishers = Publisher.objects.all()
    return render(request, "news/publisher_list.html", {
        "publishers": publishers,
    })


def publisher_detail(request, pk):
    publisher = get_object_or_404(Publisher, pk=pk)
    articles = publisher.articles.filter(approved=True)
    subscribed = (
        request.user.is_authenticated and request.user.is_reader
        and request.user.subscribed_publishers.filter(pk=pk).exists()
    )
    return render(request, "news/publisher_detail.html", {
        "publisher": publisher, "articles": articles,
        "subscribed": subscribed,
    })


def journalist_detail(request, pk):
    journalist = get_object_or_404(User, pk=pk, role=Role.JOURNALIST)
    articles = journalist.articles.filter(approved=True)
    subscribed = (
        request.user.is_authenticated and request.user.is_reader
        and request.user.subscribed_journalists.filter(pk=pk).exists()
    )
    return render(request, "news/journalist_detail.html", {
        "journalist": journalist, "articles": articles,
        "subscribed": subscribed,
    })


def newsletter_list(request):
    newsletters = Newsletter.objects.select_related("author")
    return render(request, "news/newsletter_list.html", {
        "newsletters": newsletters,
    })


def newsletter_detail(request, pk):
    newsletter = get_object_or_404(Newsletter, pk=pk)
    articles = newsletter.articles.filter(approved=True)
    return render(request, "news/newsletter_detail.html", {
        "newsletter": newsletter, "articles": articles,
    })


# ---------------------------------------------------------------------------
# Accounts
# ---------------------------------------------------------------------------

def register(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f"Welcome, {user.username}!")
        return redirect("dashboard")
    return render(request, "news/register.html", {"form": form})


@login_required
def dashboard(request):
    """Send each role to its own starting page."""
    user = request.user
    if user.is_editor:
        return redirect("review_queue")
    if user.is_journalist:
        return redirect("my_work")
    return redirect("my_feed")


# ---------------------------------------------------------------------------
# Readers: subscriptions and personal feed
# ---------------------------------------------------------------------------

@login_required
def my_feed(request):
    user = request.user
    if not user.is_reader:
        raise PermissionDenied("Only readers have a feed.")
    articles = Article.objects.filter(approved=True).filter(
        Q(publisher__in=user.subscribed_publishers.all())
        | Q(author__in=user.subscribed_journalists.all())
    ).distinct().select_related("author", "publisher")
    return render(request, "news/my_feed.html", {
        "articles": articles,
        "publishers": user.subscribed_publishers.all(),
        "journalists": user.subscribed_journalists.all(),
    })


@login_required
@require_POST
def toggle_subscription(request, kind, pk):
    """Subscribe to, or unsubscribe from, a publisher or journalist."""
    user = request.user
    if not user.is_reader:
        raise PermissionDenied("Only readers can subscribe.")
    if kind == "publisher":
        target = get_object_or_404(Publisher, pk=pk)
        subscriptions = user.subscribed_publishers
    elif kind == "journalist":
        target = get_object_or_404(User, pk=pk, role=Role.JOURNALIST)
        subscriptions = user.subscribed_journalists
    else:
        raise PermissionDenied("Unknown subscription type.")

    if subscriptions.filter(pk=target.pk).exists():
        subscriptions.remove(target)
        messages.info(request, f"Unsubscribed from {target}.")
    else:
        subscriptions.add(target)
        messages.success(request, f"Subscribed to {target}.")
    return redirect(request.POST.get("next") or "my_feed")


# ---------------------------------------------------------------------------
# Journalists: articles and newsletters
# ---------------------------------------------------------------------------

@login_required
@permission_required("news.add_article", raise_exception=True)
def my_work(request):
    return render(request, "news/my_work.html", {
        "articles": request.user.articles.select_related("publisher"),
        "newsletters": request.user.newsletters.all(),
    })


@login_required
@permission_required("news.add_article", raise_exception=True)
def article_create(request):
    form = ArticleForm(request.POST or None, author=request.user)
    if request.method == "POST" and form.is_valid():
        article = form.save(commit=False)
        article.author = request.user
        article.save()
        messages.success(request, "Article submitted for editor approval.")
        return redirect("my_work")
    return render(request, "news/form.html", {
        "form": form, "title": "Write an article",
    })


@login_required
@permission_required("news.change_article", raise_exception=True)
def article_edit(request, pk):
    article = get_object_or_404(Article, pk=pk)
    _check_owner_or_editor(request.user, article)
    form = ArticleForm(request.POST or None, instance=article)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Article updated.")
        return redirect("article_detail", pk=article.pk)
    return render(request, "news/form.html", {
        "form": form, "title": "Edit article",
    })


@login_required
@permission_required("news.delete_article", raise_exception=True)
def article_delete(request, pk):
    article = get_object_or_404(Article, pk=pk)
    _check_owner_or_editor(request.user, article)
    if request.method == "POST":
        article.delete()
        messages.success(request, "Article deleted.")
        return redirect("dashboard")
    return render(request, "news/confirm_delete.html", {"object": article})


@login_required
@permission_required("news.add_newsletter", raise_exception=True)
def newsletter_create(request):
    form = NewsletterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        newsletter = form.save(commit=False)
        newsletter.author = request.user
        newsletter.save()
        form.save_m2m()
        messages.success(request, "Newsletter created.")
        return redirect("newsletter_detail", pk=newsletter.pk)
    return render(request, "news/form.html", {
        "form": form, "title": "Create a newsletter",
    })


@login_required
@permission_required("news.change_newsletter", raise_exception=True)
def newsletter_edit(request, pk):
    newsletter = get_object_or_404(Newsletter, pk=pk)
    _check_owner_or_editor(request.user, newsletter)
    form = NewsletterForm(request.POST or None, instance=newsletter)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Newsletter updated.")
        return redirect("newsletter_detail", pk=newsletter.pk)
    return render(request, "news/form.html", {
        "form": form, "title": "Edit newsletter",
    })


@login_required
@permission_required("news.delete_newsletter", raise_exception=True)
def newsletter_delete(request, pk):
    newsletter = get_object_or_404(Newsletter, pk=pk)
    _check_owner_or_editor(request.user, newsletter)
    if request.method == "POST":
        newsletter.delete()
        messages.success(request, "Newsletter deleted.")
        return redirect("newsletter_list")
    return render(request, "news/confirm_delete.html", {"object": newsletter})


# ---------------------------------------------------------------------------
# Editors: review and approve
# ---------------------------------------------------------------------------

@login_required
@permission_required("news.approve_article", raise_exception=True)
def review_queue(request):
    pending = Article.objects.filter(approved=False).select_related(
        "author", "publisher"
    )
    return render(request, "news/review_queue.html", {"articles": pending})


@login_required
@permission_required("news.approve_article", raise_exception=True)
@require_POST
def article_approve(request, pk):
    article = get_object_or_404(Article, pk=pk)
    if article.approved:
        messages.info(request, "That article was already approved.")
    else:
        # Saving the approval triggers the signal in news/signals.py,
        # which emails subscribers and posts to /api/approved/.
        article.approve(request.user)
        messages.success(
            request,
            f"Approved '{article.title}'. Subscribers have been notified.",
        )
    return redirect("review_queue")
