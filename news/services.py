"""Actions that run when an editor approves an article.

These functions are called by the approval signal in :mod:`news.signals`:

* :func:`email_subscribers` emails the article to subscribed readers.
* :func:`post_approved_article` sends it to the app's own
  ``/api/approved/`` endpoint, simulating sharing it with another service.
"""
import logging

import requests
from django.conf import settings
from django.core.mail import send_mail
from django.db.models import Q
from django.template.loader import render_to_string

from .models import Role, User

logger = logging.getLogger(__name__)


def get_subscriber_emails(article):
    """Find the readers who should be emailed about an article.

    A reader qualifies if they subscribe to the article's journalist, or
    to its publisher (when it has one).

    :param article: The approved article.
    :type article: news.models.Article
    :returns: Sorted list of unique email addresses.
    :rtype: list[str]
    """
    subscription = Q(subscribed_journalists=article.author)
    if article.publisher_id:
        subscription |= Q(subscribed_publishers=article.publisher)
    readers = User.objects.filter(subscription, role=Role.READER).distinct()
    return sorted({reader.email for reader in readers if reader.email})


def email_subscribers(article):
    """Email the approved article to each of its subscribers.

    Each reader gets their own email, so addresses are never shared.
    Email errors are logged instead of crashing the approval.

    :param article: The approved article.
    :type article: news.models.Article
    :returns: The number of readers emailed (0 if none or on error).
    :rtype: int
    """
    recipients = get_subscriber_emails(article)
    if not recipients:
        return 0
    body = render_to_string("news/emails/article_approved.txt", {
        "article": article,
    })
    try:
        # One email per reader, so readers can't see each other's addresses.
        for email in recipients:
            send_mail(f"New article: {article.title}", body, None, [email])
    except Exception:
        logger.exception("Could not email subscribers for %s", article)
        return 0
    return len(recipients)


def post_approved_article(article):
    """POST the approved article to the app's own ``/api/approved/``.

    This simulates sharing the article with an external service. The
    request includes the ``X-Internal-Token`` header so only the app itself
    can write to the approval log.

    :param article: The approved article.
    :type article: news.models.Article
    :returns: ``True`` if the API accepted the article, otherwise ``False``.
    :rtype: bool
    """
    url = settings.API_BASE_URL.rstrip("/") + "/api/approved/"
    payload = {
        "article_id": article.pk,
        "title": article.title,
        "source": article.source,
    }
    headers = {"X-Internal-Token": settings.INTERNAL_API_TOKEN}
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=5)
        response.raise_for_status()
    except requests.RequestException as error:
        logger.warning(
            "Could not post approved article %s: %s", article.pk, error
        )
        return False
    return True
