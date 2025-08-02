from django.urls import path
from . import views

app_name = 'cards'

urlpatterns = [
    path('', views.deck_list, name='deck_list'),
    path('deck/create/', views.deck_create, name='deck_create'),
    path('deck/<int:pk>/', views.deck_detail, name='deck_detail'),
    path('deck/<int:deck_pk>/card/create/', views.card_create, name='card_create'),
    path('deck/<int:deck_pk>/study/', views.study_session, name='study_session'),
    path('deck/<int:deck_pk>/start-pomodoro/', views.start_pomodoro_study, name='start_pomodoro_study'),
]
