from django.urls import path
from . import views

app_name = 'timer'

urlpatterns = [
    path('', views.timer_dashboard, name='dashboard'),
    path('start/', views.start_session, name='start_session'),
    path('session/<int:session_id>/control/', views.control_session, name='control_session'),
    path('session/<int:session_id>/status/', views.session_status, name='session_status'),
    path('stats/', views.productivity_stats, name='stats'),
    path('settings/', views.pattern_settings, name='pattern_settings'),
]
