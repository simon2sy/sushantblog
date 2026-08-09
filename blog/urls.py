from django.urls import path

from . import views

app_name = "blog"

urlpatterns = [
    path("", views.landing, name="landing"),
    path("post/<slug:slug>/", views.post_detail, name="post_detail"),
    path("post/<slug:slug>/like/", views.toggle_like, name="toggle_like"),
    path("category/<slug:slug>/", views.category_posts, name="category_posts"),
    path("robots.txt", views.robots_txt, name="robots_txt"),
    # Admin auth + blog management (kept off /admin/ which Django admin owns)
    path("account/login/", views.admin_login, name="admin_login"),
    path("account/logout/", views.admin_logout, name="admin_logout"),
    path("account/post/new/", views.add_post, name="add_post"),
]
