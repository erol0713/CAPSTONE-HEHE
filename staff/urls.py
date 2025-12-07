from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='staff_dashboard'),
    path('dogs/', views.manage_dogs, name='manage_dogs'),
    path('captured-reports/', views.captured_reports_admin, name='captured_reports_admin'),
    path('match-dogs/', views.match_dogs, name='match_dogs'),
    path('adoptions/', views.adoption_requests, name='adoption_requests_admin'),
    path('reclaims/', views.reclaim_requests, name='reclaim_requests_admin'),
    path('payments/', views.payments_admin, name='payments_admin'),
]
