from django.urls import path

from . import views

app_name = 'shop'

urlpatterns = [
    path('', views.catalog, name='catalog'),
    path('product/<int:pk>/', views.product_detail, name='product_detail'),
    path('seller/add/', views.add_product, name='add_product'),
    path('seller/products/', views.my_products, name='my_products'),
    path('seller/products/<int:pk>/toggle/', views.toggle_availability, name='toggle_availability'),
    path('seller/products/<int:pk>/delete/', views.delete_product, name='delete_product'),
    path('auth/eitaa/', views.eitaa_auth, name='eitaa_auth'),
    path('auth/me/', views.current_user, name='current_user'),
]
