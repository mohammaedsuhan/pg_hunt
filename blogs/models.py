from django.db import models
from django.db.models import Avg
from django.contrib.auth.models import User
from django.utils.text import slugify


class UserProfile(models.Model):
    ROLE_CHOICES = (
        ("customer", "Customer"),
        ("pg_owner", "PG Owner"),
    )
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="customer")
    phone = models.CharField(max_length=20, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} ({self.get_role_display()})"


def get_user_role(user):
    """Return 'admin' for superusers, or the profile role ('pg_owner' / 'customer')."""
    if not user or not user.is_authenticated:
        return None
    if user.is_superuser:
        return "admin"
    profile = getattr(user, "profile", None)
    if profile:
        return profile.role
    return "pg_owner" if user.is_staff else "customer"


class Category(models.Model):
    category_name = models.CharField(max_length=50, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Location / Area'
        verbose_name_plural = 'Locations / Areas'

    def __str__(self):
        return self.category_name


STATUS_CHOICES = (
    ("Draft", "Draft"),
    ("Published", "Published"),
)

GENDER_CHOICES = (
    ("Boys", "Boys"),
    ("Girls", "Girls"),
    ("Co-ed", "Co-ed"),
)

SHARING_CHOICES = (
    ("Single", "Single Sharing"),
    ("Double", "Double Sharing"),
    ("Triple", "Triple Sharing"),
    ("Multiple", "Single / Double / Triple"),
)

AMENITY_CHOICES = (
    ("Wi-Fi", "High-Speed Wi-Fi"),
    ("Food Included", "Food Included (3 Meals)"),
    ("AC", "Air Conditioning (AC)"),
    ("Laundry", "Laundry / Washing Machine"),
    ("Parking", "2-Wheeler / Car Parking"),
    ("Power Backup", "24/7 Power Backup"),
    ("CCTV", "CCTV & Biometric Security"),
    ("Housekeeping", "Daily Housekeeping"),
    ("Attached Bath", "Attached Bathroom"),
    ("Gym", "Fitness / Gym Access"),
)


class Blog(models.Model):
    title = models.CharField(max_length=100, verbose_name="PG Name")
    slug = models.SlugField(max_length=150, unique=True, blank=True)
    category = models.ForeignKey(Category, on_delete=models.CASCADE, verbose_name="Location / Area")
    author = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="PG Owner")
    featured_image = models.ImageField(upload_to='uploads/%Y/%m/%d', verbose_name="PG Photo")
    short_description = models.TextField(max_length=500, verbose_name="Short Highlight")
    blog_body = models.TextField(max_length=2000, verbose_name="Full Details & House Rules")

    # PG Hunt specific fields
    rent = models.PositiveIntegerField(default=8000, verbose_name="Monthly Rent (INR)")
    deposit = models.PositiveIntegerField(default=15000, verbose_name="Security Deposit (INR)")
    gender = models.CharField(max_length=20, choices=GENDER_CHOICES, default="Co-ed", verbose_name="Allowed For")
    sharing_type = models.CharField(max_length=20, choices=SHARING_CHOICES, default="Double", verbose_name="Sharing Type")
    address = models.CharField(max_length=255, blank=True, default="", verbose_name="Full Address / Landmark")
    amenities = models.CharField(max_length=300, blank=True, default="Wi-Fi, Food Included, Laundry")
    contact_phone = models.CharField(max_length=20, blank=True, default="", verbose_name="Owner Contact Phone")
    contact_email = models.EmailField(max_length=100, blank=True, default="", verbose_name="Owner Contact Email")
    available_beds = models.PositiveIntegerField(default=5, verbose_name="Available Beds")

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="Draft")
    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'PG Listing'
        verbose_name_plural = 'PG Listings'

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Keep unique slug generation pattern: slugify(title) + '-' + str(id)
        expected_slug = f"{slugify(self.title)}-{self.id}"
        if not self.slug:
            self.slug = expected_slug
            super().save(update_fields=['slug'])

    def amenities_list(self):
        if not self.amenities:
            return []
        return [item.strip() for item in self.amenities.split(',') if item.strip()]

    def average_rating(self):
        avg = self.comment_set.aggregate(avg_rating=Avg('rating'))['avg_rating']
        return round(avg, 1) if avg is not None else None

    def review_count(self):
        return self.comment_set.count()


RATING_CHOICES = (
    (5, "5 - Excellent"),
    (4, "4 - Very Good"),
    (3, "3 - Good"),
    (2, "2 - Fair"),
    (1, "1 - Poor"),
)


class Comment(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    blog = models.ForeignKey(Blog, on_delete=models.CASCADE)
    rating = models.PositiveSmallIntegerField(choices=RATING_CHOICES, default=5)
    comment = models.TextField(max_length=500, verbose_name="Review")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Tenant Review'
        verbose_name_plural = 'Tenant Reviews'

    def __str__(self):
        return f"{self.rating}★ - {self.comment[:40]}"


INQUIRY_STATUS_CHOICES = (
    ("Pending", "Pending"),
    ("Confirmed", "Confirmed"),
    ("Visited", "Visited"),
    ("Cancelled", "Cancelled"),
)


class VisitInquiry(models.Model):
    pg = models.ForeignKey(Blog, on_delete=models.CASCADE, related_name='inquiries')
    customer = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='visit_inquiries',
    )
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20)
    email = models.EmailField(max_length=100)
    preferred_sharing = models.CharField(max_length=20, choices=SHARING_CHOICES, default="Double")
    visit_date = models.DateField()
    message = models.TextField(max_length=500, blank=True)
    status = models.CharField(max_length=20, choices=INQUIRY_STATUS_CHOICES, default="Pending")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Visit Inquiry'
        verbose_name_plural = 'Visit Inquiries'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} -> {self.pg.title} ({self.status})"
