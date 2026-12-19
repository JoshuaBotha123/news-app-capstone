def roles(request):
    """Make the user's role easy to check in templates."""
    user = request.user
    return {
        "is_reader": user.is_authenticated and user.is_reader,
        "is_journalist": user.is_authenticated and user.is_journalist,
        "is_editor": user.is_authenticated and user.is_editor,
    }
