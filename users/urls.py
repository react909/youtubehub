from django.urls import path
from . import views

app_name = 'users'

urlpatterns = [
    path('register/', views.register, name='register'),
    path('login/', views.login_user, name='login'),
    path('logout/', views.logout_user, name='logout'),
    path('profile/<str:username>/', views.profile, name='profile'),
    path('profile/edit/', views.edit_profile, name='edit_profile'),
    path("users/profile/edit/", views.edit_profile, name="edit_profile"),
    path('liked/', views.liked_videos, name='liked_videos'),
    path('subscriptions/', views.subscriptions, name='subscriptions'),
    path('profile/<str:username>/followers/', views.followers_list, name='followers_list'),
    path('profile/<str:username>/following/', views.following_list, name='following_list'),
    path('video/<int:video_id>/likes/', views.video_likes_list, name='video_likes_list'),
    path('profile/<str:username>/likes/', views.user_likes_list, name='user_likes_list'),
    path('toggle_subscription/<str:username>/', views.toggle_subscription, name='toggle_subscription'),
    path('profile/<str:username>/', views.profile, name='profile'),
    path('chat/<str:username>/', views.chat_view, name='chat'),
    path("profile/<str:username>/followers/", views.followers_list, name="followers"),
    path("profile/<str:username>/following/", views.following_list, name="following"),
    path('chat/<str:username>/', views.chat_view, name='chat'),
    path('chat/<str:username>/fetch/', views.fetch_messages, name='fetch_messages'),
    path('subscribe/<int:user_id>/status/', views.subscribe_status, name='subscribe_status'),
    path('subscribe/<int:user_id>/', views.subscribe_toggle, name='subscribe_toggle'),
]
