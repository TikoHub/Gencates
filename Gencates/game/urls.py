from django.urls import path
from .views import get_referral_link, leaderboards, game_page, create_user_or_login, telegram_login, choose_fraction
from django.views.generic import TemplateView

urlpatterns = [
    path('game/', game_page, name='game_page'),
    path('landing/', TemplateView.as_view(template_name="landing.html"), name='landing'),
    path('telegram_login/', telegram_login, name='telegram_login'),
    path('create_user_or_login/', create_user_or_login, name='create_user_or_login'),

    path('get-referral-link/', get_referral_link, name='get_referral_link'),
    path('leaderboards/', leaderboards, name='leaderboards'),
    path('choose-fraction/', choose_fraction, name='choose_fraction'),

]
