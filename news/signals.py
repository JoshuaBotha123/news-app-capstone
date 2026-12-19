"""Django signals.

- After migrate: create the role groups.
- After a user is saved: put them in their role's group, and clear the
  reader-only subscription fields for journalists and editors.
- When an article changes from unapproved to approved: email subscribers
  and POST the article to /api/approved/.
"""
from django.db import transaction
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from .models import Article, User
from .roles import assign_role_group, create_role_groups
from .services import email_subscribers, post_approved_article


def setup_groups(sender, **kwargs):
    create_role_groups()


@receiver(post_save, sender=User)
def sync_user_role(sender, instance, **kwargs):
    assign_role_group(instance)
    if not instance.is_reader:
        # Reader fields don't apply to other roles, so they are emptied.
        instance.subscribed_publishers.clear()
        instance.subscribed_journalists.clear()


@receiver(pre_save, sender=Article)
def remember_previous_approval(sender, instance, **kwargs):
    """Store whether the article was already approved before this save."""
    if instance.pk:
        previous = Article.objects.filter(pk=instance.pk).values_list(
            "approved", flat=True
        ).first()
        instance._was_approved = bool(previous)
    else:
        instance._was_approved = False


@receiver(post_save, sender=Article)
def article_approved(sender, instance, **kwargs):
    """Run the approval actions once, when an article becomes approved."""
    if instance.approved and not getattr(instance, "_was_approved", False):
        # Wait until the database save is final before telling anyone.
        transaction.on_commit(lambda: _notify(instance))


def _notify(article):
    email_subscribers(article)
    post_approved_article(article)
