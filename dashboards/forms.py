from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from blogs.models import AMENITY_CHOICES, Blog, Category, VisitInquiry


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = '__all__'
        labels = {
            'category_name': 'Location / Area Name',
        }


class BlogPostForm(forms.ModelForm):
    amenities_selected = forms.MultipleChoiceField(
        choices=AMENITY_CHOICES,
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label="Amenities",
    )

    class Meta:
        model = Blog
        fields = (
            'title',
            'category',
            'featured_image',
            'rent',
            'deposit',
            'gender',
            'sharing_type',
            'available_beds',
            'address',
            'contact_phone',
            'contact_email',
            'short_description',
            'blog_body',
            'status',
            'is_featured',
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.amenities:
            existing = [item.strip() for item in self.instance.amenities.split(',') if item.strip()]
            self.fields['amenities_selected'].initial = existing
        else:
            self.fields['amenities_selected'].initial = ['Wi-Fi', 'Food Included', 'Laundry']

    def save(self, commit=True):
        instance = super().save(commit=False)
        selected = self.cleaned_data.get('amenities_selected', [])
        instance.amenities = ', '.join(selected)
        if commit:
            instance.save()
        return instance


class InquiryStatusForm(forms.ModelForm):
    class Meta:
        model = VisitInquiry
        fields = ('status',)


class AddUserForm(UserCreationForm):
    class Meta:
        model = User
        fields = (
            'username',
            'email',
            'first_name',
            'last_name',
            'is_active',
            'is_staff',
            'is_superuser',
            'groups',
            'user_permissions',
        )


class EditUserForm(forms.ModelForm):
    class Meta:
        model = User
        fields = (
            'username',
            'email',
            'first_name',
            'last_name',
            'is_active',
            'is_staff',
            'is_superuser',
            'groups',
            'user_permissions',
        )
