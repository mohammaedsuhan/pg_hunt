from django.contrib import admin
from django.urls import include, path
from django.conf.urls.static import static
from django.conf import settings
from blogs import views as BlogsView
from . import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.home, name='home'),
    path('location/', include('blogs.urls')),
    path('category/', include('blogs.urls')),
    path('pg/<slug:slug>/', BlogsView.blogs, name='pg_detail'),
    path('blogs/<slug:slug>/', BlogsView.blogs, name='blogs'),

    # Search & customer visits
    path('search/', BlogsView.search, name='search'),
    path('my-visits/', BlogsView.my_visits, name='my_visits'),

    # Separate Customer & PG Owner Auth
    path('register/', views.register, name='register'),
    path('pg-register/', views.pg_register, name='pg_register'),
    path('login/', views.customer_login, name='login'),
    path('customer-login/', views.customer_login, name='customer_login'),
    path('pg-login/', views.pg_login, name='pg_login'),
    path('auth/google/start/', views.google_oauth_start, name='google_oauth_start'),
    path('auth/google/callback/', views.google_oauth_callback, name='google_oauth_callback'),
    path('logout/', views.logout, name='logout'),

    # Dashboards (PG Owner & Superuser)
    path('dashboard/', include('dashboards.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
