from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='user_dashboard'),
    path('notifications/', views.notifications, name='user_notifications'),
    path('settings/', views.settings_view, name='user_settings'),
    path('adopt/', views.adopt_dog, name='adoption_apply'),
    path('adopt/<int:dog_id>/', views.adopt_dog_detail, name='adoption_detail'),
    path('staff/shortcuts/', views.staff_shortcuts, name='staff_shortcuts'),
]
