"""Forms for the news website."""
from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import Article, Newsletter, Publisher, Role, User


class RegisterForm(UserCreationForm):
    """Sign-up form. Editors are appointed by an admin, not self-registered."""

    email = forms.EmailField(required=True)
    role = forms.ChoiceField(
        choices=[(Role.READER, "Reader"), (Role.JOURNALIST, "Journalist")],
        widget=forms.RadioSelect,
        initial=Role.READER,
        label="I am a",
    )

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email", "role",
                  "password1", "password2"]

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("That email is already registered.")
        return email


class ArticleForm(forms.ModelForm):
    class Meta:
        model = Article
        fields = ["title", "content", "publisher"]
        widgets = {"content": forms.Textarea(attrs={"rows": 12})}
        help_texts = {
            "publisher": "Leave empty to publish as an independent journalist."
        }

    def __init__(self, *args, author=None, **kwargs):
        super().__init__(*args, **kwargs)
        # Only offer publishers the journalist actually works for.
        author = author or getattr(self.instance, "author", None)
        if author is not None:
            self.fields["publisher"].queryset = Publisher.objects.filter(
                journalists=author
            )
        self.fields["publisher"].required = False


class NewsletterForm(forms.ModelForm):
    class Meta:
        model = Newsletter
        fields = ["title", "description", "articles"]
        widgets = {"articles": forms.CheckboxSelectMultiple}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Newsletters may only contain approved articles.
        self.fields["articles"].queryset = Article.objects.filter(
            approved=True
        )
