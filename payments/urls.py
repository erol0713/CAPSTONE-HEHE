from django.urls import path
from . import views

urlpatterns = [
    path('checkout/', views.checkout, name='checkout'),
    path('success/', views.payment_success, name='payment_success'),
    path('history/', views.payment_history, name='payment_history'),
    path('penalties/', views.penalties, name='penalties'),
    path('mock/<int:payment_id>/', views.mock_checkout, name='mock_checkout'),
    path('paymongo/webhook/', views.paymongo_webhook, name='paymongo_webhook'),
]
