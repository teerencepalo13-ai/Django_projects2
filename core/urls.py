from django.contrib.auth import views as auth_views
from django.urls import path
from . import views

urlpatterns = [
    # Root URL & Menu
    path('', views.customer_menu_view, name='home'),
    path('menu/', views.customer_menu_view, name='menu'),

    # Instant Purchase & Session Cart Routes
    path('buy/<int:product_id>/', views.buy_product, name='buy_product'),
    path('cart/add/<int:product_id>/', views.cart_add, name='cart_add'),
    path('cart/remove/<int:product_id>/', views.cart_remove, name='cart_remove'),
    path('cart/undo/', views.cart_undo_last, name='cart_undo_last'),
    path('cart/checkout/', views.place_cart_order, name='place_cart_order'),

    # Authentication URLs
    path('login/', auth_views.LoginView.as_view(template_name='core/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='login'), name='logout'),

    # Dashboard & Admin Management URLs
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('dashboard/pos-order/', views.create_pos_order, name='create_pos_order'),
    path('inventory/', views.inventory_view, name='inventory'),
    path('inventory/add/', views.add_product, name='add_product'),
    path('inventory/edit/<int:product_id>/', views.edit_product, name='edit_product'),
    path('inventory/delete/<int:product_id>/', views.delete_product, name='delete_product'),
    path('sales/', views.sales_view, name='sales'),
    path('dashboard/sales/', views.sales_view, name='sales_log'),
    path('dashboard/order/<int:order_id>/status/', views.update_order_status, name='update_order_status'),
]