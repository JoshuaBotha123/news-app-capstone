"""API permissions based on the user's role group permissions."""
from django.conf import settings
from rest_framework.permissions import SAFE_METHODS, BasePermission


class ModelRolePermission(BasePermission):
    """Check the group permission for the action being performed.

    The view sets `perm_model` (e.g. "article"). GET needs view_<model>,
    POST needs add_<model>, PUT/PATCH need change_<model> and DELETE needs
    delete_<model>. Journalists may only change or delete their own items;
    editors may change or delete any.
    """

    action_perms = {
        "GET": "view", "HEAD": "view", "OPTIONS": "view",
        "POST": "add", "PUT": "change", "PATCH": "change",
        "DELETE": "delete",
    }

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated):
            return False
        action = self.action_perms.get(request.method)
        return user.has_perm(f"news.{action}_{view.perm_model}")

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        if request.user.is_editor:
            return True
        return obj.author_id == request.user.id


class IsEditor(BasePermission):
    """Only users allowed to approve articles (editors)."""

    message = "Only editors can approve articles."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.has_perm("news.approve_article")
        )


class IsReader(BasePermission):
    message = "Only readers have subscriptions."

    def has_permission(self, request, view):
        return bool(
            request.user and request.user.is_authenticated
            and request.user.is_reader
        )


class HasInternalToken(BasePermission):
    """Allows the app's own approval signal to post to /api/approved/."""

    def has_permission(self, request, view):
        token = request.headers.get("X-Internal-Token", "")
        return bool(token) and token == settings.INTERNAL_API_TOKEN
