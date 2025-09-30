from django import forms
from .models import Profile

class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ['avatar', 'bio', 'website', 'location']
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Расскажите о себе...', 'class': 'form-control'}),
            'website': forms.URLInput(attrs={'placeholder': 'https://example.com', 'class': 'form-control'}),
            'location': forms.TextInput(attrs={'placeholder': 'Город, страна', 'class': 'form-control'}),
        }