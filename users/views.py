import json
import logging  # Добавил для extra дебага, круто для адекватности

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib import messages
from django.http import JsonResponse, HttpResponseBadRequest
from django.views.decorators.http import require_POST, require_GET

# ИСПРАВЛЕННЫЕ ИМПОРТЫ:
from videos.models import Video, Short, Like, Comment  # Убрал Subscription отсюда
from users.models import Profile, Subscription, Message  # Добавил Message — фикс ошибки!
from users.forms import ProfileForm

# Extra логгер для дебага, чтоб адекватно видеть проблемы
logger = logging.getLogger(__name__)

@login_required
@require_GET
def fetch_messages(request, username):
    if not request.user.is_authenticated:  # Extra проверка, чтоб адекватно
        logger.warning('Unauthorized access to fetch_messages')
        return JsonResponse({'error': 'Not authenticated'}, status=403)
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
            'avatar': m.sender.profile.avatar.url if m.sender.profile.avatar else '/static/chat/default_avatar.png',
            'is_verified': m.sender.profile.is_verified if hasattr(m.sender, 'profile') else False
        } for m in messages
    ]
    return JsonResponse({'messages': messages_list})

@login_required
def chat_view(request, username):
    if not request.user.is_authenticated:  # Extra, адекватно redirect
        logger.warning('Unauthorized access to chat_view')
        return redirect('users:login')
    chat_user = get_object_or_404(User, username=username)

    if request.method == "POST":
        try:
            data = json.loads(request.body) if request.content_type == 'application/json' else request.POST
            content = data.get('content')
            if content:
                message = Message.objects.create(sender=request.user, recipient=chat_user, content=content)
                logger.info(f'Message created from {request.user.username} to {chat_user.username}')
                return JsonResponse({
                    'success': True,
                    'message': {
                        'sender': request.user.username,
                        'content': content,
                        'timestamp': message.timestamp.strftime('%H:%M'),
                        'avatar': request.user.profile.avatar.url if request.user.profile.avatar else '/static/chat/default_avatar.png',
                        'is_verified': request.user.profile.is_verified if hasattr(request.user, 'profile') else False
                    }
                })
            return HttpResponseBadRequest('No content')
        except json.JSONDecodeError:
            logger.error('Invalid JSON in chat_view POST')
            return HttpResponseBadRequest('Invalid JSON')
        except Exception as e:
            logger.error(f'Error in chat_view POST: {str(e)}')
            return HttpResponseBadRequest('Server error')

    messages = Message.objects.filter(
        sender__in=[request.user, chat_user],
        recipient__in=[request.user, chat_user]
    ).order_by('timestamp')

    return render(request, 'chat/chat.html', {
        'chat_user': chat_user,
        'messages': messages,
    })

@login_required
def toggle_subscription(request, username):
    channel = get_object_or_404(User, username=username)
    subscriber = request.user

    if channel == subscriber:
        return redirect("users:profile", username=username)  # Добавил users:

    subscription, created = Subscription.objects.get_or_create(
        subscriber=subscriber, channel=channel
    )

    if not created:  # уже подписан → отписываем
        subscription.delete()

    return redirect("users:profile", username=username)  # Добавил users:


@login_required
@require_GET
def subscribe_status(request, username):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Not authenticated'}, status=403)
    target_user = get_object_or_404(User, username=username)
    subscribed = Subscription.objects.filter(subscriber=request.user, channel=target_user).exists()
    return JsonResponse({'subscribed': subscribed})

@login_required
@require_POST
def subscribe_toggle(request, username):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Not authenticated'}, status=403)
    target_user = get_object_or_404(User, username=username)
    try:
        data = json.loads(request.body)
        subscribe = data.get('subscribe', True)
        if subscribe:
            Subscription.objects.get_or_create(subscriber=request.user, channel=target_user)
        else:
            Subscription.objects.filter(subscriber=request.user, channel=target_user).delete()
        return JsonResponse({'subscribed': subscribe})
    except json.JSONDecodeError:
        return HttpResponseBadRequest('Invalid JSON')

@login_required
def edit_profile(request):
    try:
        profile = Profile.objects.get(user=request.user)
    except Profile.DoesNotExist:
        # Если профиля нет - создаем
        profile = Profile.objects.create(user=request.user)

    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            return redirect('users:profile', username=request.user.username)
    else:
        form = ProfileForm(instance=profile)

    return render(request, 'users/edit_profile.html', {'form': form, 'profile': profile})


@login_required
def followers_list(request, username):
    """Страница подписчиков пользователя"""
    user = get_object_or_404(User, username=username)

    # Альтернативный способ: через модель Subscription
    subscriptions = Subscription.objects.filter(channel=user)
    followers = [sub.subscriber for sub in subscriptions]

    return render(request, 'users/followers_list.html', {
        'profile_user': user,
        'followers': followers,
        'followers_count': len(followers)
    })


@login_required
def following_list(request, username):
    """Страница подписок пользователя"""
    user = get_object_or_404(User, username=username)

    # Альтернативный способ: через модель Subscription
    subscriptions = Subscription.objects.filter(subscriber=user)
    following = [sub.channel for sub in subscriptions]

    return render(request, 'users/following_list.html', {
        'profile_user': user,
        'following': following,
        'following_count': len(following)
    })



def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Регистрация прошла успешно!')
            return redirect('videos:home')  # ИЗМЕНИЛИ здесь
        else:
            messages.error(request, 'Ошибка регистрации.')
    else:
        form = UserCreationForm()
    return render(request, 'users/register.html', {'form': form})

def login_user(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f'Добро пожаловать, {username}!')
                return redirect('videos:home')  # ИЗМЕНИЛИ здесь
    else:
        form = AuthenticationForm()
    return render(request, 'users/login.html', {'form': form})

def logout_user(request):
    logout(request)
    messages.info(request, 'Вы вышли из системы.')
    return redirect('videos:home')


def profile(request, username):
    user = get_object_or_404(User, username=username)
    profile = get_object_or_404(Profile, user=user)

    # Видео пользователя
    videos = Video.objects.filter(author=user)

    # Шорты пользователя
    shorts = Short.objects.filter(author=user)

    # Проверяем, подписан ли текущий пользователь
    is_subscribed = False
    if request.user.is_authenticated and request.user != user:
        is_subscribed = Subscription.objects.filter(
            subscriber=request.user,
            channel=user
        ).exists()

    # ПРАВИЛЬНАЯ СТАТИСТИКА:
    total_views = sum(video.views for video in videos) + sum(short.views for short in shorts)
    total_videos = videos.count()  # ✅ ТОЛЬКО видео (без шортов)
    total_shorts = shorts.count()  # ✅ ОТДЕЛЬНО шорты
    subscribers_count = user.user_subscribers.count()
    user_subscriptions = user.user_subscriptions.count()

    # Считаем ВСЕ лайки
    total_likes = 0
    for video in videos:
        total_likes += video.likes_count
    for short in shorts:
        total_likes += short.likes_count

    return render(request, 'users/profile.html', {
        'profile_user': user,
        'profile': profile,
        'videos': videos,
        'shorts': shorts,
        'is_subscribed': is_subscribed,
        'total_views': total_views,
        'total_videos': total_videos,  # ✅ Только видео
        'total_shorts': total_shorts,  # ✅ Только шорты
        'subscribers_count': subscribers_count,
        'user_subscriptions': user_subscriptions,
        'total_likes': total_likes,
    })


@login_required
def liked_videos(request):
    # Видео, которые пользователь лайкнул + оптимизация запросов
    user_likes = Like.objects.filter(
        user=request.user,
        like_status=True
    ).select_related('video', 'video__author', 'video__author__profile')

    liked_videos = [like.video for like in user_likes]

    return render(request, 'users/liked_videos.html', {
        'liked_videos': liked_videos
    })

@login_required
def subscriptions(request):
    # Каналы, на которые подписан пользователь
    user_subs = Subscription.objects.filter(subscriber=request.user)
    channels = [sub.channel for sub in user_subs]

    # Видео от подписок
    sub_videos = Video.objects.filter(author__in=channels).order_by('-created_at')

    return render(request, 'users/subscriptions.html', {
        'channels': channels,
        'sub_videos': sub_videos
    })





@login_required
def video_likes_list(request, video_id):
    """Страница кто лайкнул видео"""
    video = get_object_or_404(Video, id=video_id)
    likes = Like.objects.filter(video=video, like_status=True)
    users_who_liked = [like.user for like in likes]

    return render(request, 'users/video_likes_list.html', {
        'video': video,
        'users_who_liked': users_who_liked,
        'likes_count': likes.count()
    })


@login_required
def user_likes_list(request, username):
    """Страница всех лайков пользователя (кто лайкнул его видео)"""
    user = get_object_or_404(User, username=username)

    # Все лайки на видео этого пользователя
    video_likes = Like.objects.filter(video__author=user, like_status=True)

    # Группируем по пользователям
    user_likes_count = {}
    for like in video_likes:
        if like.user in user_likes_count:
            user_likes_count[like.user] += 1
        else:
            user_likes_count[like.user] = 1

    # Сортируем по количеству лайков
    sorted_users = sorted(user_likes_count.items(), key=lambda x: x[1], reverse=True)

    return render(request, 'users/user_likes_list.html', {
        'profile_user': user,
        'user_likes': sorted_users,
        'total_likes_count': video_likes.count(),
        'unique_likers_count': len(user_likes_count)
    })


