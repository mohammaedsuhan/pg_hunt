from datetime import date
from django import forms
from .models import Comment, VisitInquiry


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ('rating', 'comment')
        widgets = {
            'rating': forms.Select(attrs={'class': 'form-control'}),
            'comment': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Share your experience with food, cleanliness, safety, and owner support...',
            }),
        }


class VisitInquiryForm(forms.ModelForm):
    class Meta:
        model = VisitInquiry
        fields = ('name', 'phone', 'email', 'preferred_sharing', 'visit_date', 'message')
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Your full name'}),
            'phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '10-digit mobile number'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'you@example.com'}),
            'preferred_sharing': forms.Select(attrs={'class': 'form-control'}),
            'visit_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date', 'min': date.today().isoformat()}),
            'message': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Any questions? (e.g. move-in date, parking, food timings)',
            }),
        }
