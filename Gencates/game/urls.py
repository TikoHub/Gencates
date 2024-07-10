from django.urls import path
from .views import get_referral_link, register_with_referral, create_user_or_login, leaderboards, game_page, \
    check_user_session, telegram_login_callback
from django.urls import path
from django.views.generic import TemplateView

urlpatterns = [
    path('api/game/', game_page, name='telegram_login_callback'),
    path('landing/', TemplateView.as_view(template_name="landing.html"), name='landing'),
    path('api/check_user_session/', check_user_session, name='check_user_session'),
    path('api/telegram_login_callback/', telegram_login_callback, name='telegram_login_callback'),


    path('api/get-referral-link/', get_referral_link, name='get_referral_link'),
    path('api/create_user_or_login/', create_user_or_login, name='create_user_or_login'),
    path('api/leaderboards/', leaderboards, name='leaderboards'),

]
