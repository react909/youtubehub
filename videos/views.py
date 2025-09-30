import json
import subprocess

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST, require_GET

from .forms import VideoForm
from django.contrib.auth.models import User
from .models import Video, Like, Comment, Short, ShortLike, ShortComment
from users.models import Subscription

def home(request):
    videos = Video.objects.all().order_by('-created_at')
    shorts = Short.objects.all().order_by('-created_at')  # добавил шортсы сюда

    return render(request, 'videos/home.html', {
        'videos': videos,
        'shorts': shorts,
    })

@require_POST
@login_required
def like_short(request, short_id):
    short = get_object_or_404(Short, id=short_id)
    data = json.loads(request.body)  # <-- вот здесь
    like_status = data.get('like_status', True)

    try:
        like = ShortLike.objects.get(user=request.user, short=short)
        if like.like_status == like_status:
            like.delete()
            liked = False
        else:
            like.like_status = like_status
            like.save()
            liked = True
    except ShortLike.DoesNotExist:
        ShortLike.objects.create(user=request.user, short=short, like_status=like_status)
        liked = True

    likes_count = short.likes_count
    return JsonResponse({'liked': liked, 'likes_count': likes_count})

@require_GET
def get_short_comments(request, short_id):
    short = get_object_or_404(Short, id=short_id)
    comments = ShortComment.objects.filter(short=short).order_by('-created_at')
    data = [{'author': c.user.username, 'text': c.text, 'created_at': c.created_at.isoformat()} for c in comments]
    return JsonResponse(data, safe=False)

@require_POST
@login_required
def add_short_comment(request, short_id):
    short = get_object_or_404(Short, id=short_id)
    data = request.json()
    text = data.get('text')
    if text:
        comment = ShortComment.objects.create(user=request.user, short=short, text=text)
        return JsonResponse({'id': comment.id, 'author': request.user.username, 'text': text, 'created_at': comment.created_at.isoformat()})
    return JsonResponse({'error': 'No text'}, status=400)

@require_GET
def get_short_comments_count(request, short_id):
    short = get_object_or_404(Short, id=short_id)
    return JsonResponse({'count': short.comments_count})

@require_GET
@login_required
def get_short_like_status(request, short_id):
    short = get_object_or_404(Short, id=short_id)
    try:
        like = ShortLike.objects.get(user=request.user, short=short)
        return JsonResponse({'liked': like.like_status, 'likes_count': short.likes_count})
    except ShortLike.DoesNotExist:
        return JsonResponse({'liked': False, 'likes_count': short.likes_count})

def shorts_list(request):
    shorts = Short.objects.all().order_by('-created_at')
    return render(request, 'videos/shorts.html', {'shorts': shorts})

def short_detail(request, short_id):
    short = get_object_or_404(Short, id=short_id)
    short.views += 1
    short.save()

    # Проверяем подписку
    is_following = False
    if request.user.is_authenticated:
        is_following = Subscription.objects.filter(
            subscriber=request.user,
            channel=short.author
        ).exists()

    return render(request, 'videos/short_detail.html', {
        'short': short,
        'is_following': is_following
    })


@login_required
def upload_video(request):
    if request.method == 'POST':
        form = VideoForm(request.POST, request.FILES)
        if form.is_valid():
            video = form.save(commit=False)
            video.author = request.user

            # Сохраняем оригинальное видео
            video.save()

            # ✅ ОБРАБОТКА ВИДЕО ДЛЯ УЛУЧШЕНИЯ КАЧЕСТВА
            if video.is_hd_premium:
                process_hd_video(video)

            return redirect('videos:home')
    else:
        form = VideoForm()

    return render(request, 'videos/upload.html', {'form': form})


@login_required
def delete_video(request, video_id):
    video = get_object_or_404(Video, id=video_id)

    # Проверяем, что пользователь является автором
    if video.author != request.user:
        return redirect('videos:home')

    if request.method == 'POST':
        video.delete()
        return redirect('users:profile', username=request.user.username)

    return render(request, 'videos/confirm_delete.html', {'video': video})

@login_required
def upload_short(request):
    if request.method == 'POST':
        title = request.POST.get('title')
        video_file = request.FILES.get('video_file')

        if title and video_file:
            Short.objects.create(
                title=title,
                video_file=video_file,
                author=request.user
            )
            return redirect('videos:shorts_list')

    return render(request, 'videos/upload_short.html')


@login_required
@require_POST
def like_video(request, video_id):
    video = get_object_or_404(Video, id=video_id)
    like_status = request.POST.get('like_status')

    # Преобразуем строку в булево значение
    if like_status == 'true':
        like_status = True
    elif like_status == 'false':
        like_status = False
    else:
        like_status = None

    # Ищем существующий лайк
    try:
        like = Like.objects.get(user=request.user, video=video)
        if like.like_status == like_status:
            # Если нажали на ту же кнопку - удаляем лайк
            like.delete()
        else:
            # Если нажали другую кнопку - обновляем
            like.like_status = like_status
            like.save()
    except Like.DoesNotExist:
        # Создаем новый лайк
        if like_status is not None:
            Like.objects.create(user=request.user, video=video, like_status=like_status)

    # Считаем лайки/дизлайки
    likes_count = Like.objects.filter(video=video, like_status=True).count()
    dislikes_count = Like.objects.filter(video=video, like_status=False).count()

    # Получаем текущий лайк пользователя
    user_like = None
    try:
        user_like_obj = Like.objects.get(user=request.user, video=video)
        user_like = user_like_obj.like_status
    except Like.DoesNotExist:
        pass

    return JsonResponse({
        'likes_count': likes_count,
        'dislikes_count': dislikes_count,
        'user_like': user_like
    })


def short_detail(request, short_id):
    short = get_object_or_404(Short, id=short_id)
    short.views += 1
    short.save()

    # Проверяем подписку
    is_subscribed = False
    if request.user.is_authenticated:
        is_subscribed = Subscription.objects.filter(
            subscriber=request.user,
            channel=short.author
        ).exists()

    return render(request, 'videos/short_detail.html', {
        'short': short,
        'is_subscribed': is_subscribed  # Исправлено на is_subscribed
    })

def video_detail(request, video_id):
    video = get_object_or_404(Video, id=video_id)
    video.views += 1
    video.save()

    # Получаем лайк текущего пользователя
    user_like = None
    if request.user.is_authenticated:
        try:
            like = Like.objects.get(user=request.user, video=video)
            user_like = like.like_status
        except Like.DoesNotExist:
            pass

    # Получаем комментарии для этого видео
    comments = Comment.objects.filter(video=video).order_by('-created_at')

    # Обработка нового комментария
    if request.method == 'POST' and request.user.is_authenticated:
        comment_text = request.POST.get('comment_text')
        if comment_text:
            Comment.objects.create(
                user=request.user,
                video=video,
                text=comment_text
            )
            return redirect('videos:video_detail', video_id=video.id)

    return render(request, 'videos/video_detail.html', {
        'video': video,
        'user_like': user_like,
        'comments': comments
    })


def process_hd_video(video):
    """Обработка видео для улучшения качества"""
    try:
        input_path = video.video_file.path
        output_filename = f"hd_{os.path.basename(input_path)}"
        output_path = os.path.join(settings.MEDIA_ROOT, 'videos', output_filename)

        # Команды ffmpeg для улучшения качества
        commands = [
            'ffmpeg', '-i', input_path,
            '-c:v', 'libx265',  # Более эффективный кодек
            '-crf', '23',  # Качество (меньше = лучше)
            '-preset', 'medium',  # Скорость кодирования
            '-c:a', 'aac',  # Аудио кодек
            '-b:a', '192k',  # Битрейт аудио
            '-movflags', '+faststart',  # Для быстрого старта
            output_path
        ]

        # Запускаем обработку
        result = subprocess.run(commands, capture_output=True, text=True)

        if result.returncode == 0:
            # Обновляем видео файл на обработанный
            video.video_file.name = f'videos/{output_filename}'
            video.save()
            print("✅ Видео успешно обработано в HD качестве!")
        else:
            print(f"❌ Ошибка обработки: {result.stderr}")

    except Exception as e:
        print(f"❌ Ошибка: {e}")

        @require_GET
        def get_short_comments(request, short_id):
            short = get_object_or_404(Short, id=short_id)
            comments = ShortComment.objects.filter(short=short).select_related('user').order_by('-created_at')

            # ✅ Кэшируем комментарии на 5 минут
            from django.core.cache import cache
            cache_key = f'short_comments_{short_id}'
            cached_comments = cache.get(cache_key)

            if cached_comments is None:
                data = [{
                    'author': c.user.username,
                    'text': c.text,
                    'created_at': c.created_at.isoformat(),
                    'id': c.id  # ✅ Добавляем ID комментария
                } for c in comments]
                cache.set(cache_key, data, 300)  # 5 минут
            else:
                data = cached_comments

            return JsonResponse(data, safe=False)

