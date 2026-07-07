from django.urls import path
from . import views
from django.shortcuts import redirect

urlpatterns = [
    path('', lambda req: redirect('dashboard')), # root redirect
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('trends/', views.trends_view, name='trends'),
    path('flood-analysis/', views.flood_analysis_view, name='flood_analysis'),
    path('reports/', views.reports_view, name='reports'),
    path('map/', views.map_view, name='map'),
]
