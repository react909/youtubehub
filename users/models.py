import json

from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponseBadRequest
from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.http import require_GET


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    bio = models.TextField(max_length=500, blank=True)
    website = models.URLField(blank=True)
    location = models.CharField(max_length=100, blank=True)

    # ✅ поле для галочки (верификации)
    is_verified = models.BooleanField(default=False)

    def __str__(self):
        return self.user.username

    def subscribers_count(self):
        """Количество подписчиков"""
        return self.user.subscribers.count()

    def check_auto_verification(self):
        """Автоматическая верификация при 1000 подписчиков"""
        if self.subscribers_count() >= 1000 and not self.is_verified:
            self.is_verified = True
            self.save()
        return self.is_verified
    class Meta:
        permissions = [
            ("can_verify", "Может верифицировать пользователей"),
        ]


# Автоматически создаем профиль при создании пользователя
@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)


@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    instance.profile.save()

class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    message = models.CharField(max_length=255)
    notification_type = models.CharField(max_length=20, choices=[
        ('like', 'Лайк'),
        ('comment', 'Комментарий'),
        ('subscription', 'Подписка'),
        ('mention', 'Упоминание')
    ])
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    content_url = models.URLField(blank=True)  # Ссылка на контент

    def __str__(self):
        return f"{self.user.username}: {self.message}"

    def get_absolute_url(self):
        return self.content_url if self.content_url else '#'

    class Meta:
        ordering = ['-created_at']

class Subscription(models.Model):
    subscriber = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="user_subscriptions"  # было "subscriptions"
    )  # кто подписывается

    channel = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="user_subscribers"  # было "subscribers"
    )  # на кого подписан

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('subscriber', 'channel')

    def __str__(self):
        return f"{self.subscriber.username} → {self.channel.username}"



class Message(models.Model):
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_messages')
    content = models.TextField(blank=True, null=True)
    file = models.FileField(upload_to='chat_files/', blank=True, null=True)  # Добавьте это поле
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['timestamp']

    def __str__(self):
        return f"{self.sender} to {self.recipient}: {self.content[:20]}"


@login_required
def chat_view(request, username):
    chat_user = get_object_or_404(User, username=username)

    if request.method == "POST":
        try:
            data = json.loads(request.body) if request.content_type == 'application/json' else request.POST
            content = data.get('content')
            if content:
                message = Message.objects.create(sender=request.user, recipient=chat_user, content=content)
                return JsonResponse({
                    'success': True,
                    'message': {
                        'sender': request.user.username,
                        'content': content,
                        'timestamp': message.timestamp.strftime('%H:%M'),
                        'avatar': request.user.profile.avatar.url if hasattr(request.user, 'profile') and request.user.profile.avatar else '/static/chat/default_avatar.png',
                        'is_verified': request.user.profile.is_verified if hasattr(request.user, 'profile') else False
                    }
                })  # Возвращаем new message для live append
            return HttpResponseBadRequest('No content')
        except json.JSONDecodeError:
            return HttpResponseBadRequest('Invalid JSON')

    messages = Message.objects.filter(
        sender__in=[request.user, chat_user],
        recipient__in=[request.user, chat_user]
    ).order_by('timestamp')

    return render(request, 'chat/chat.html', {
        'chat_user': chat_user,
        'messages': messages,
    })


@login_required
@require_GET
def fetch_messages(request, username):
    chat_user = get_object_or_404(User, username=username)
    messages = Message.objects.filter(
        sender__in=[request.user, chat_user],
        recipient__in=[request.user, chat_user]
    ).order_by('timestamp')

    messages_list = [
        {
            'sender': m.sender.username,
            'content': m.content,
            'timestamp': m.timestamp.strftime('%H:%M'),
            'avatar': m.sender.profile.avatar.url if hasattr(m.sender, 'profile') and m.sender.profile.avatar else '/static/chat/default_avatar.png',  # Fallback аватар
            'is_verified': m.sender.profile.is_verified if hasattr(m.sender, 'profile') else False  # Галочка для дизайна
        } for m in messages
    ]
    return JsonResponse({'messages': messages_list})

