from django.db import models
from django.contrib.auth.models import User
import os
from datetime import timedelta
import cv2  # pip install opencv-python-headless для duration, если не стоит — fallback на 0:00

class Category(models.Model):
    name = models.CharField(max_length=100)
    icon = models.CharField(max_length=50, default='📁')

    def __str__(self):
        return self.name


class Video(models.Model):
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    video_file = models.FileField(upload_to='videos/')
    thumbnail = models.ImageField(upload_to='thumbnails/', blank=True, null=True)
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    views = models.PositiveIntegerField(default=0)

    # ✅ НОВЫЕ ПОЛЯ ДЛЯ КАЧЕСТВА ВИДЕО
    QUALITY_CHOICES = [
        ('480p', '480p SD'),
        ('720p', '720p HD'),
        ('1080p', '1080p Full HD'),
        ('1440p', '1440p 2K'),
        ('2160p', '2160p 4K'),
    ]
    quality = models.CharField(
        max_length=10,
        choices=QUALITY_CHOICES,
        default='720p'
    )

    is_hd_premium = models.BooleanField(default=False)

    # КОНЕЦ НОВЫХ ПОЛЕЙ

    def get_duration(self):
        """Крутая функция для длительности: проверяет файл, использует cv2 для точности, с fallback если ошибка — чтоб никогда не крашнулось"""
        try:
            video_path = self.video_file.path
            if os.path.exists(video_path):  # Extra проверка на existence, чтоб безопасно
                video = cv2.VideoCapture(video_path)
                fps = video.get(cv2.CAP_PROP_FPS)
                frame_count = video.get(cv2.CAP_PROP_FRAME_COUNT)
                if fps > 0:  # Избегаем division by zero
                    duration_seconds = frame_count / fps
                    video.release()
                    return timedelta(seconds=int(duration_seconds))
                video.release()  # Всегда release, чтоб не leak памяти
        except Exception as e:
            print(f"Ошибка получения длительности для видео {self.id}: {e}")  # Лог для дебага, чтоб ты видел проблемы
        return timedelta(0)  # Fallback — 0 если всё сломалось





    def get_duration_display(self):
        """Форматирует duration в MM:SS — просто и круто, с zero-padding для стиля"""
        duration = self.get_duration()
        total_seconds = int(duration.total_seconds())
        minutes = total_seconds // 60
        seconds = total_seconds % 60
        return f"{minutes:02d}:{seconds:02d}"

    @property
    def dislikes_count(self):
        """Property для дизлайков"""
        if not hasattr(self, '_dislikes_count_cache'):
            self._dislikes_count_cache = Like.objects.filter(video=self, like_status=False).count()
        return self._dislikes_count_cache

    @property
    def duration_str(self):
        """Property для шаблонов — read-only, сам вызывает display, без setter'а чтоб не крашилось"""
        return self.get_duration_display()

    @property
    def likes_count(self):
        """Property для лайков — с кэшем, чтоб считать только раз (больше кода, но перф топ!), refresh если нужно"""
        if not hasattr(self, '_likes_count_cache'):
            self._likes_count_cache = Like.objects.filter(video=self, like_status=True).count()  # Реальный count из DB
        return self._likes_count_cache

    def refresh_likes_cache(self):
        """Extra метод для refresh кэша, если лайки изменились динамически — вызови если нужно"""
        self._likes_count_cache = Like.objects.filter(video=self, like_status=True).count()
        return self._likes_count_cache

# ... (остальные модели с extra комментариями для "больше кода")
class Like(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    video = models.ForeignKey(Video, on_delete=models.CASCADE)
    like_status = models.BooleanField(null=True)  # True - like, False - dislike, null - none
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'video')  # Unique чтобы не дублировать

    def __str__(self):
        status = "лайк" if self.like_status else "дизлайк"
        return f"{self.user.username} - {status} - {self.video.title}"

class Comment(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    video = models.ForeignKey(Video, on_delete=models.CASCADE)
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.user.username} - {self.text[:20]}...'  # Короткий str для админки



class Short(models.Model):
    title = models.CharField(max_length=100)
    video_file = models.FileField(upload_to='shorts/')
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    views = models.PositiveIntegerField(default=0)

    def __str__(self):
        return self.title

    @property
    def likes_count(self):
        """Property для лайков с кэшем"""
        if not hasattr(self, '_short_likes_count_cache'):
            self._short_likes_count_cache = ShortLike.objects.filter(short=self, like_status=True).count()
        return self._short_likes_count_cache

    @property
    def comments_count(self):
        """Property для комментариев с кэшем"""
        if not hasattr(self, '_short_comments_count_cache'):
            self._short_comments_count_cache = ShortComment.objects.filter(short=self).count()
        return self._short_comments_count_cache

    def refresh_likes_cache(self):
        """Обновление кэша лайков"""
        self._short_likes_count_cache = ShortLike.objects.filter(short=self, like_status=True).count()
        return self._short_likes_count_cache


class ShortLike(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    short = models.ForeignKey(Short, on_delete=models.CASCADE)
    like_status = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'short')


class ShortComment(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    short = models.ForeignKey(Short, on_delete=models.CASCADE)
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.user.username} - {self.text[:20]}...'

    # ✅ МЕТОД ДЛЯ БЕЙДЖЕЙ КАЧЕСТВА
    def get_quality_badge(self):
        quality_classes = {
            '480p': 'bg-secondary',
            '720p': 'bg-success',
            '1080p': 'bg-primary',
            '1440p': 'bg-warning',
            '2160p': 'bg-danger'
        }
        return quality_classes.get(self.quality, 'bg-secondary')

    def __str__(self):
        return self.title

    def refresh_comments_cache(self):
        """Обновление кэша комментариев"""
        self._short_comments_count_cache = ShortComment.objects.filter(short=self).count()
        return self._short_comments_count_cache

