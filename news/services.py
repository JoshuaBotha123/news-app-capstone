"""What happens when an article is approved: emails and the API log."""
import logging

import requests
from django.conf import settings
from django.core.mail import send_mail
from django.db.models import Q
from django.template.loader import render_to_string

from .models import Role, User

logger = logging.getLogger(__name__)


def get_subscriber_emails(article):
    """Emails of readers subscribed to the article's journalist/publisher."""
    subscription = Q(subscribed_journalists=article.author)
    if article.publisher_id:
        subscription |= Q(subscribed_publishers=article.publisher)
    readers = User.objects.filter(subscription, role=Role.READER).distinct()
    return sorted({reader.email for reader in readers if reader.email})


def email_subscribers(article):
    """Email the approved article to its subscribers.

    Returns the number of people emailed. Email errors are logged instead
    of crashing the approval.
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
    """Send the approved article to our own API endpoint /api/approved/.

    This simulates sharing the article with an external service. Returns
    True if the API accepted it. Network errors are logged, not raised.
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
