from django import forms
from .models import Video

class VideoForm(forms.ModelForm):
    class Meta:
        model = Video
        fields = ['title', 'description', 'video_file', 'thumbnail', 'quality', 'is_hd_premium', 'category']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Введите название видео...'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Опишите ваше видео...'
            }),
            'video_file': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'video/*'
            }),
            'thumbnail': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
            'quality': forms.Select(attrs={
                'class': 'form-control',
                'title': 'Выберите качество видео'
            }),
            'is_hd_premium': forms.CheckboxInput(attrs={
                'class': 'form-check-input',
                'title': 'Включить премиум обработку'
            }),
            'category': forms.Select(attrs={
                'class': 'form-control'
            }),
        }
        labels = {
            'is_hd_premium': '🎯 HD Премиум качество',
            'quality': '📹 Качество видео',
        }