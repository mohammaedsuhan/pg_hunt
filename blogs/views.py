from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .forms import ReviewForm, VisitInquiryForm
from .models import Blog, Category, Comment, GENDER_CHOICES, SHARING_CHOICES, VisitInquiry


def _filter_pg_listings(queryset, params):
    """Apply PG Hunt search & filter parameters cleanly to a Blog queryset."""
    keyword = (params.get('keyword') or '').strip()
    category_id = (params.get('category') or '').strip()
    max_rent = (params.get('max_rent') or '').strip()
    gender = (params.get('gender') or '').strip()
    sharing_type = (params.get('sharing_type') or '').strip()

    if keyword:
        queryset = queryset.filter(
            Q(title__icontains=keyword)
            | Q(short_description__icontains=keyword)
            | Q(blog_body__icontains=keyword)
            | Q(address__icontains=keyword)
            | Q(amenities__icontains=keyword)
            | Q(category__category_name__icontains=keyword)
        )

    if category_id.isdigit():
        queryset = queryset.filter(category_id=int(category_id))

    if max_rent.isdigit():
        queryset = queryset.filter(rent__lte=int(max_rent))

    valid_genders = {choice[0] for choice in GENDER_CHOICES}
    if gender in valid_genders:
        queryset = queryset.filter(gender=gender)

    valid_sharing = {choice[0] for choice in SHARING_CHOICES}
    if sharing_type in valid_sharing:
        queryset = queryset.filter(sharing_type=sharing_type)

    return queryset, {
        'keyword': keyword,
        'selected_category': category_id,
        'max_rent': max_rent,
        'selected_gender': gender,
        'selected_sharing': sharing_type,
    }


def posts_by_category(request, category_id):
    category = get_object_or_404(Category, pk=category_id)
    posts = Blog.objects.filter(status='Published', category=category_id).order_by('-updated_at')
    context = {
        'posts': posts,
        'category': category,
    }
    return render(request, 'posts_by_category.html', context)


def blogs(request, slug):
    single_blog = get_object_or_404(Blog, slug=slug, status='Published')
    if not request.user.is_authenticated:
        messages.info(request, 'Please sign in or sign up to view full PG details, book a visit, and read reviews.')
        return redirect(f"{reverse('customer_login')}?next={request.get_full_path()}")

    initial_inquiry = {}
    if request.user.is_authenticated:
        full_name = f"{request.user.first_name} {request.user.last_name}".strip() or request.user.username
        profile = getattr(request.user, 'profile', None)
        initial_inquiry = {
            'name': full_name,
            'email': request.user.email,
            'phone': profile.phone if profile else '',
            'preferred_sharing': single_blog.sharing_type,
        }
    else:
        initial_inquiry = {'preferred_sharing': single_blog.sharing_type}

    review_form = ReviewForm()
    inquiry_form = VisitInquiryForm(initial=initial_inquiry)

    if request.method == 'POST':
        action = request.POST.get('action', 'review')
        if action == 'inquiry':
            inquiry_form = VisitInquiryForm(request.POST)
            if inquiry_form.is_valid():
                inquiry = inquiry_form.save(commit=False)
                inquiry.pg = single_blog
                if request.user.is_authenticated:
                    inquiry.customer = request.user
                inquiry.save()
                messages.success(request, 'Your visit request has been sent to the PG owner! They will contact you shortly.')
                return HttpResponseRedirect(request.path_info)
            messages.error(request, 'Please fix the errors in the visit request form.')
        else:
            if not request.user.is_authenticated:
                messages.error(request, 'Please login as a customer to submit a review.')
                return redirect('customer_login')
            review_form = ReviewForm(request.POST)
            if review_form.is_valid():
                comment = review_form.save(commit=False)
                comment.user = request.user
                comment.blog = single_blog
                comment.save()
                messages.success(request, 'Thank you! Your rating and review have been posted.')
                return HttpResponseRedirect(request.path_info)
            messages.error(request, 'Please provide both a valid rating and review.')

    comments = Comment.objects.filter(blog=single_blog).select_related('user').order_by('-created_at')
    comment_count = comments.count()

    context = {
        'single_blog': single_blog,
        'comments': comments,
        'comment_count': comment_count,
        'average_rating': single_blog.average_rating(),
        'review_form': review_form,
        'inquiry_form': inquiry_form,
        'amenities': single_blog.amenities_list(),
    }
    return render(request, 'blogs.html', context)


def search(request):
    base_qs = Blog.objects.filter(status='Published').select_related('category', 'author').order_by('-is_featured', 'rent')
    blogs_qs, filter_state = _filter_pg_listings(base_qs, request.GET)

    context = {
        'blogs': blogs_qs,
        'gender_choices': GENDER_CHOICES,
        'sharing_choices': SHARING_CHOICES,
        **filter_state,
    }
    return render(request, 'search.html', context)


@login_required(login_url='customer_login')
def my_visits(request):
    inquiries = VisitInquiry.objects.filter(customer=request.user).select_related('pg', 'pg__category')
    return render(request, 'my_visits.html', {'inquiries': inquiries})
