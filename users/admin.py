# users/admin.py
from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from django.utils.translation import gettext_lazy as _
from .models import Profile

class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    verbose_name = "Профиль"
    verbose_name_plural = "Профили"
    fk_name = 'user'

@admin.action(description='Отметить выбранные профили как верифицированные')
def make_verified(modeladmin, request, queryset):
    # проверяем право
    if not request.user.has_perm('users.can_verify'):
        modeladmin.message_user(request, "Нет прав для верификации.", level=messages.ERROR)
        return
    updated = queryset.update(is_verified=True)
    modeladmin.message_user(request, f"Верифицировано {updated} профил(ей).", level=messages.SUCCESS)

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'is_verified', 'subscribers_count_display')
    search_fields = ('user__username', 'user__email')
    list_filter = ('is_verified',)
    actions = [make_verified]

    def subscribers_count_display(self, obj):
        """Попытка корректно посчитать подписчиков независимо от related_name"""
        user = obj.user
        # возможные related_name, которые встречались в проекте — проверим их
        candidates = ('subscribers', 'user_subscribers', 'user_subscriptions', 'subscriptions', 'video_subscribers', 'video_subscriptions')
        for rel in candidates:
            if hasattr(user, rel):
                try:
                    manager = getattr(user, rel)
                    if hasattr(manager, 'count'):
                        return manager.count()
                except Exception:
                    continue
        # fallback: попробуем импортировать Subscription модели в users/videos и посчитать по полю channel
        try:
            from users.models import Subscription as SubU
            return SubU.objects.filter(channel=user).count()
        except Exception:
            try:
                from videos.models import Subscription as SubV
                return SubV.objects.filter(channel=user).count()
            except Exception:
                return 0
    subscribers_count_display.short_description = "Подписчики"

# Переиспользуем стандартный UserAdmin, но добавим inline профиля
class UserAdmin(BaseUserAdmin):
    inlines = (ProfileInline,)

# пере-регистрируем User в админке
admin.site.unregister(User)
admin.site.register(User, UserAdmin)
