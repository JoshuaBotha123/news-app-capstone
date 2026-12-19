from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    # Public
    path("", views.home, name="home"),
    path("articles/<int:pk>/", views.article_detail, name="article_detail"),
    path("publishers/", views.publisher_list, name="publisher_list"),
    path("publishers/<int:pk>/", views.publisher_detail,
         name="publisher_detail"),
    path("journalists/<int:pk>/", views.journalist_detail,
         name="journalist_detail"),
    path("newsletters/", views.newsletter_list, name="newsletter_list"),
    path("newsletters/<int:pk>/", views.newsletter_detail,
         name="newsletter_detail"),

    # Accounts
    path("register/", views.register, name="register"),
    path("login/", auth_views.LoginView.as_view(
        template_name="news/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("dashboard/", views.dashboard, name="dashboard"),

    # Readers
    path("feed/", views.my_feed, name="my_feed"),
    path("subscribe/<str:kind>/<int:pk>/", views.toggle_subscription,
         name="toggle_subscription"),

    # Journalists
    path("my-work/", views.my_work, name="my_work"),
    path("articles/new/", views.article_create, name="article_create"),
    path("articles/<int:pk>/edit/", views.article_edit, name="article_edit"),
    path("articles/<int:pk>/delete/", views.article_delete,
         name="article_delete"),
    path("newsletters/new/", views.newsletter_create,
         name="newsletter_create"),
    path("newsletters/<int:pk>/edit/", views.newsletter_edit,
         name="newsletter_edit"),
    path("newsletters/<int:pk>/delete/", views.newsletter_delete,
         name="newsletter_delete"),

    # Editors
    path("review/", views.review_queue, name="review_queue"),
    path("articles/<int:pk>/approve/", views.article_approve,
         name="article_approve"),
]
