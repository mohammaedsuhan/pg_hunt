from django.contrib import admin
from .models import Category, Blog, Comment, UserProfile, VisitInquiry


class BlogAdmin(admin.ModelAdmin):
    prepopulated_fields = {'slug': ('title',)}
    list_display = ('title', 'category', 'author', 'rent', 'gender', 'sharing_type', 'status', 'is_featured')
    search_fields = ('id', 'title', 'category__category_name', 'address', 'status')
    list_filter = ('status', 'gender', 'sharing_type', 'category', 'is_featured')
    list_editable = ('is_featured', 'status')


class VisitInquiryAdmin(admin.ModelAdmin):
    list_display = ('name', 'pg', 'phone', 'visit_date', 'preferred_sharing', 'status', 'created_at')
    list_filter = ('status', 'preferred_sharing', 'visit_date')
    search_fields = ('name', 'phone', 'email', 'pg__title')
    list_editable = ('status',)


admin.site.register(UserProfile)
admin.site.register(Category)
admin.site.register(Blog, BlogAdmin)
admin.site.register(Comment)
admin.site.register(VisitInquiry, VisitInquiryAdmin)
