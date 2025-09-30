from django.contrib import admin
from .models import Category, Video, Like, Comment, Short, ShortLike

admin.site.register(Category)
admin.site.register(Video)
admin.site.register(Like)
admin.site.register(Comment)
admin.site.register(Short)
admin.site.register(ShortLike)