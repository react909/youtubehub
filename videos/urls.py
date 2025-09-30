from django.urls import path
from . import views

app_name = 'videos'

urlpatterns = [
    path('', views.home, name='home'),
    path('upload/', views.upload_video, name='upload'),
    path('video/<int:video_id>/', views.video_detail, name='video_detail'),
    path('video/<int:video_id>/like/', views.like_video, name='like_video'),
    # path('subscribe/<int:channel_id>/', views.toggle_subscription, name='toggle_subscription'),
    path('shorts/', views.shorts_list, name='shorts_list'),
    path('short/<int:short_id>/', views.short_detail, name='short_detail'),
    path('upload/short/', views.upload_short, name='upload_short'),
    path('video/<int:video_id>/delete/', views.delete_video, name='delete_video'),
    path('shorts/<int:short_id>/like/', views.like_short, name='like_short'),
    path('shorts/<int:short_id>/comments/', views.get_short_comments, name='get_short_comments'),
    path('shorts/<int:short_id>/comments/add/', views.add_short_comment, name='add_short_comment'),
    path('shorts/<int:short_id>/comments/count/', views.get_short_comments_count, name='get_short_comments_count'),
    path('shorts/<int:short_id>/like/status/', views.get_short_like_status, name='get_short_like_status'),
    path('upload/', views.upload_video, name='upload_video'),
]