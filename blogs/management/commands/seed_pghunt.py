from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils.text import slugify

from assignments.models import About, SocialLink
from blogs.models import Blog, Category, Comment, UserProfile


class Command(BaseCommand):
    help = 'Configure superuser and seed PG Hunt locations, owners, customers, listings, and reviews.'

    def handle(self, *args, **options):
        # 1. Create / update requested superuser
        superuser, created = User.objects.get_or_create(
            username='mohammedsuhan690@gmail.com',
            defaults={
                'email': 'mohammedsuhan690@gmail.com',
                'first_name': 'Mohammed',
                'last_name': 'Suhan',
                'is_staff': True,
                'is_superuser': True,
            },
        )
        superuser.email = 'mohammedsuhan690@gmail.com'
        superuser.is_staff = True
        superuser.is_superuser = True
        superuser.set_password('Suhan@12345')
        superuser.save()
        self.stdout.write(self.style.SUCCESS('Superuser ready: mohammedsuhan690@gmail.com'))

        # 2. Sample PG Owner & Customer accounts
        pg_owner, _ = User.objects.get_or_create(
            username='pgowner_demo',
            defaults={
                'email': 'owner@pghunt.local',
                'first_name': 'Arjun',
                'last_name': 'Verma',
            },
        )
        pg_owner.set_password('Owner@12345')
        pg_owner.save()
        UserProfile.objects.update_or_create(
            user=pg_owner,
            defaults={'role': 'pg_owner', 'phone': '+91 98765 43210'},
        )

        customer, _ = User.objects.get_or_create(
            username='customer_demo',
            defaults={
                'email': 'customer@pghunt.local',
                'first_name': 'Rahul',
                'last_name': 'Sharma',
            },
        )
        customer.set_password('Customer@12345')
        customer.save()
        UserProfile.objects.update_or_create(
            user=customer,
            defaults={'role': 'customer', 'phone': '+91 91234 56789'},
        )

        # 3. Clean old blog demo entries if present and seed PG Hunt Locations
        old_blog_categories = ['Sports', 'Technology', 'Politics', 'Science', 'Business', 'Entertainment', 'Fashion']
        Category.objects.filter(category_name__in=old_blog_categories).delete()

        locations = ['Koramangala', 'Indiranagar', 'HSR Layout', 'BTM Layout', 'Whitefield']
        loc_map = {}
        for loc in locations:
            obj, _ = Category.objects.get_or_create(category_name=loc)
            loc_map[loc] = obj

        # 4. About & Social Links
        About.objects.all().delete()
        About.objects.create(
            about_heading='About PG Hunt',
            about_description='Find reliable Boys, Girls, and Co-ed PGs with transparent rent, verified amenities, tenant ratings, and direct owner visit booking.',
        )
        if not SocialLink.objects.exists():
            SocialLink.objects.create(platform='Instagram', link='https://instagram.com')
            SocialLink.objects.create(platform='LinkedIn', link='https://linkedin.com')

        # 5. Seed PG Listings using existing media assets
        sample_pgs = [
            {
                'title': 'Urban Nest Co-Live PG',
                'category': loc_map['Koramangala'],
                'featured_image': 'uploads/2023/03/23/310_Bisset_Ct-02-edited.jpg',
                'rent': 11500,
                'deposit': 20000,
                'gender': 'Co-ed',
                'sharing_type': 'Double',
                'available_beds': 4,
                'address': '80 Feet Road, 4th Block, Koramangala',
                'amenities': 'Wi-Fi, Food Included, AC, Laundry, CCTV, Housekeeping',
                'contact_phone': '+91 98765 43210',
                'contact_email': 'owner@pghunt.local',
                'short_description': 'Modern co-living PG near Sony Signal with high-speed Wi-Fi, 3-time homely meals, and biometric security.',
                'blog_body': 'Spacious furnished rooms with attached bathrooms, study desks, 24/7 power backup, and rooftop dining. Walking distance to tech parks, cafes, and bus stops. No curfew for working professionals.',
                'is_featured': True,
            },
            {
                'title': 'Metro Horizon Girls PG',
                'category': loc_map['Indiranagar'],
                'featured_image': 'uploads/2023/03/24/wall-street.png',
                'rent': 13500,
                'deposit': 25000,
                'gender': 'Girls',
                'sharing_type': 'Single',
                'available_beds': 2,
                'address': '12th Main, HAL 2nd Stage, Indiranagar',
                'amenities': 'Wi-Fi, Food Included, AC, CCTV, Attached Bath, Housekeeping',
                'contact_phone': '+91 98765 43210',
                'contact_email': 'owner@pghunt.local',
                'short_description': 'Safe and peaceful girls PG 400m from Indiranagar Metro station with 24/7 warden and CCTV.',
                'blog_body': 'Private single & twin rooms with wardrobe, geyser, RO drinking water, and daily housekeeping. Strict visitor policy and biometric entry for complete peace of mind.',
                'is_featured': True,
            },
            {
                'title': 'GreenView Boys Residency',
                'category': loc_map['HSR Layout'],
                'featured_image': 'uploads/2023/03/24/tech.jpg',
                'rent': 8500,
                'deposit': 15000,
                'gender': 'Boys',
                'sharing_type': 'Triple',
                'available_beds': 6,
                'address': '27th Main Road, Sector 1, HSR Layout',
                'amenities': 'Wi-Fi, Food Included, Laundry, Parking, Power Backup',
                'contact_phone': '+91 98765 43210',
                'contact_email': 'owner@pghunt.local',
                'short_description': 'Budget-friendly boys PG with 2-wheeler parking, washing machines, and North & South Indian meals.',
                'blog_body': 'Ideal for students and early-career engineers. Includes high-speed fiber internet, spacious balconies, covered bike parking, and zero brokerage.',
                'is_featured': True,
            },
            {
                'title': 'Lakefront Comfort PG',
                'category': loc_map['BTM Layout'],
                'featured_image': 'uploads/2023/03/24/ai-race.jpg',
                'rent': 9500,
                'deposit': 15000,
                'gender': 'Boys',
                'sharing_type': 'Double',
                'available_beds': 5,
                'address': '16th Main, BTM 2nd Stage',
                'amenities': 'Wi-Fi, Food Included, Laundry, Power Backup, CCTV',
                'contact_phone': '+91 98765 43210',
                'contact_email': 'owner@pghunt.local',
                'short_description': 'Well-ventilated double sharing rooms close to Silk Board and Madiwala Lake.',
                'blog_body': 'Clean ventilated rooms with individual lockers, study chairs, hygienic kitchen, and 24/7 water supply. Easy access to ORR tech corridor.',
                'is_featured': False,
            },
            {
                'title': 'ITPL Executive Co-Living',
                'category': loc_map['Whitefield'],
                'featured_image': 'uploads/2023/04/06/irrigation-small-1024x683.jpg',
                'rent': 12500,
                'deposit': 20000,
                'gender': 'Co-ed',
                'sharing_type': 'Multiple',
                'available_beds': 8,
                'address': 'Near ITPL Main Gate, Whitefield',
                'amenities': 'Wi-Fi, Food Included, AC, Gym, Parking, Power Backup, CCTV',
                'contact_phone': '+91 98765 43210',
                'contact_email': 'owner@pghunt.local',
                'short_description': 'Walk-to-work executive PG near ITPL & Hope Farm Metro with gym access and AC rooms.',
                'blog_body': 'Single, double, and triple sharing options available. Includes work-from-home desk setup, fitness zone, laundry service, and 24/7 security.',
                'is_featured': False,
            },
        ]

        for data in sample_pgs:
            pg, created_pg = Blog.objects.get_or_create(
                title=data['title'],
                defaults={
                    **data,
                    'author': pg_owner,
                    'status': 'Published',
                },
            )
            if created_pg:
                pg.slug = f"{slugify(pg.title)}-{pg.id}"
                pg.save(update_fields=['slug'])
                Comment.objects.create(
                    user=customer,
                    blog=pg,
                    rating=5 if pg.is_featured else 4,
                    comment='Very clean rooms, reliable Wi-Fi, and helpful PG owner.',
                )

        self.stdout.write(self.style.SUCCESS('Seeded PG Hunt locations, sample listings, and reviews successfully!'))
