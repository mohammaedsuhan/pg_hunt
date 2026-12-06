from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404, redirect, render
from django.template.defaultfilters import slugify
from django.urls import reverse

from blogs.models import Blog, Category, INQUIRY_STATUS_CHOICES, VisitInquiry, get_user_role
from .forms import AddUserForm, BlogPostForm, CategoryForm, EditUserForm


def pg_owner_required(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.info(request, 'Please sign in or sign up as a PG Owner to add or manage PG listings.')
            return redirect(f"{reverse('pg_login')}?next={request.get_full_path()}")
        if get_user_role(request.user) not in ('pg_owner', 'admin'):
            messages.warning(request, 'PG Owner or Admin access is required to add or manage PG listings.')
            return redirect('my_visits')
        return view_func(request, *args, **kwargs)
    return _wrapped


def _get_owner_pgs(user):
    if user.is_superuser:
        return Blog.objects.all()
    return Blog.objects.filter(author=user)


def _get_owner_inquiries(user):
    if user.is_superuser:
        return VisitInquiry.objects.all()
    return VisitInquiry.objects.filter(pg__author=user)


@pg_owner_required
def dashboard(request):
    category_count = Category.objects.count()
    owner_pgs = _get_owner_pgs(request.user)
    owner_inquiries = _get_owner_inquiries(request.user)

    context = {
        'category_count': category_count,
        'blogs_count': owner_pgs.count(),
        'inquiries_count': owner_inquiries.count(),
        'pending_inquiries_count': owner_inquiries.filter(status='Pending').count(),
    }
    return render(request, 'dashboard/dashboard.html', context)


@pg_owner_required
def categories(request):
    return render(request, 'dashboard/categories.html')


@pg_owner_required
def add_category(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Location / Area added successfully.')
            return redirect('categories')
    else:
        form = CategoryForm()
    return render(request, 'dashboard/add_category.html', {'form': form})


@pg_owner_required
def edit_category(request, pk):
    if not request.user.is_superuser:
        messages.error(request, 'Only superusers can edit locations.')
        return redirect('categories')
    category = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        form = CategoryForm(request.POST, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, 'Location / Area updated successfully.')
            return redirect('categories')
    else:
        form = CategoryForm(instance=category)
    return render(request, 'dashboard/edit_category.html', {'form': form, 'category': category})


@pg_owner_required
def delete_category(request, pk):
    if not request.user.is_superuser:
        messages.error(request, 'Only superusers can delete locations.')
        return redirect('categories')
    category = get_object_or_404(Category, pk=pk)
    category.delete()
    messages.success(request, 'Location / Area deleted.')
    return redirect('categories')


@pg_owner_required
def posts(request):
    pg_posts = _get_owner_pgs(request.user).select_related('category', 'author').order_by('-updated_at')
    return render(request, 'dashboard/posts.html', {'posts': pg_posts})


@pg_owner_required
def add_post(request):
    if request.method == 'POST':
        form = BlogPostForm(request.POST, request.FILES)
        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.save()
            title = form.cleaned_data['title']
            post.slug = slugify(title) + '-' + str(post.id)
            post.save()
            messages.success(request, 'PG Listing added successfully!')
            return redirect('posts')
    else:
        form = BlogPostForm()
    return render(request, 'dashboard/add_post.html', {'form': form})


@pg_owner_required
def edit_post(request, pk):
    post = get_object_or_404(Blog, pk=pk)
    if not request.user.is_superuser and post.author != request.user:
        messages.error(request, 'You can only edit your own PG listings.')
        return redirect('posts')

    if request.method == 'POST':
        form = BlogPostForm(request.POST, request.FILES, instance=post)
        if form.is_valid():
            post = form.save()
            title = form.cleaned_data['title']
            post.slug = slugify(title) + '-' + str(post.id)
            post.save()
            messages.success(request, 'PG Listing updated successfully!')
            return redirect('posts')
    else:
        form = BlogPostForm(instance=post)
    return render(request, 'dashboard/edit_post.html', {'form': form, 'post': post})


@pg_owner_required
def delete_post(request, pk):
    post = get_object_or_404(Blog, pk=pk)
    if not request.user.is_superuser and post.author != request.user:
        messages.error(request, 'You can only delete your own PG listings.')
        return redirect('posts')
    post.delete()
    messages.success(request, 'PG Listing deleted.')
    return redirect('posts')


@pg_owner_required
def inquiries(request):
    inquiry_list = _get_owner_inquiries(request.user).select_related('pg', 'pg__category', 'customer')
    return render(request, 'dashboard/inquiries.html', {
        'inquiries': inquiry_list,
        'status_choices': INQUIRY_STATUS_CHOICES,
    })


@pg_owner_required
def update_inquiry_status(request, pk):
    inquiry = get_object_or_404(VisitInquiry, pk=pk)
    if not request.user.is_superuser and inquiry.pg.author != request.user:
        messages.error(request, 'You can only update inquiries for your own PG listings.')
        return redirect('inquiries')

    if request.method == 'POST':
        new_status = request.POST.get('status')
        valid_statuses = {choice[0] for choice in INQUIRY_STATUS_CHOICES}
        if new_status in valid_statuses:
            inquiry.status = new_status
            inquiry.save()
            messages.success(request, f'Visit inquiry for {inquiry.name} marked as {new_status}.')
    return redirect('inquiries')


@pg_owner_required
def users(request):
    if not request.user.is_superuser:
        messages.error(request, 'Only superusers can manage users.')
        return redirect('dashboard')
    all_users = User.objects.all().select_related('profile').order_by('-date_joined')
    return render(request, 'dashboard/users.html', {'users': all_users})


@pg_owner_required
def add_user(request):
    if not request.user.is_superuser:
        messages.error(request, 'Only superusers can add users.')
        return redirect('dashboard')
    if request.method == 'POST':
        form = AddUserForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'User added successfully.')
            return redirect('users')
    else:
        form = AddUserForm()
    return render(request, 'dashboard/add_user.html', {'form': form})


@pg_owner_required
def edit_user(request, pk):
    if not request.user.is_superuser:
        messages.error(request, 'Only superusers can edit users.')
        return redirect('dashboard')
    user = get_object_or_404(User, pk=pk)
    if request.method == 'POST':
        form = EditUserForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            messages.success(request, 'User updated successfully.')
            return redirect('users')
    else:
        form = EditUserForm(instance=user)
    return render(request, 'dashboard/edit_user.html', {'form': form, 'edited_user': user})


@pg_owner_required
def delete_user(request, pk):
    if not request.user.is_superuser:
        messages.error(request, 'Only superusers can delete users.')
        return redirect('dashboard')
    user = get_object_or_404(User, pk=pk)
    if user == request.user:
        messages.error(request, 'You cannot delete your own active superuser account.')
        return redirect('users')
    user.delete()
    messages.success(request, 'User deleted.')
    return redirect('users')
