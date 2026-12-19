"""Role groups and the permissions each group gets."""
from django.contrib.auth.models import Group, Permission

from .models import Role

GROUP_FOR_ROLE = {
    Role.READER: "Readers",
    Role.JOURNALIST: "Journalists",
    Role.EDITOR: "Editors",
}

ROLE_PERMISSIONS = {
    # Readers can only view articles and newsletters.
    Role.READER: [
        "view_article", "view_newsletter", "view_publisher",
    ],
    # Editors can view, update and delete articles and newsletters,
    # and approve articles.
    Role.EDITOR: [
        "view_article", "change_article", "delete_article",
        "approve_article",
        "view_newsletter", "change_newsletter", "delete_newsletter",
        "view_publisher",
    ],
    # Journalists can create, view, update and delete articles and
    # newsletters.
    Role.JOURNALIST: [
        "add_article", "view_article", "change_article", "delete_article",
        "add_newsletter", "view_newsletter", "change_newsletter",
        "delete_newsletter",
        "view_publisher",
    ],
}


def create_role_groups():
    """Create the three role groups and give each its permissions."""
    for role, codenames in ROLE_PERMISSIONS.items():
        group, _ = Group.objects.get_or_create(name=GROUP_FOR_ROLE[role])
        permissions = Permission.objects.filter(
            content_type__app_label="news", codename__in=codenames
        )
        group.permissions.set(permissions)


def assign_role_group(user):
    """Put the user in the group that matches their role (and only that)."""
    role_groups = Group.objects.filter(name__in=GROUP_FOR_ROLE.values())
    user.groups.remove(*role_groups)
    group, _ = Group.objects.get_or_create(name=GROUP_FOR_ROLE[user.role])
    user.groups.add(group)
