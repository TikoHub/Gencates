from django.urls import path
from .views import get_referral_link,  leaderboards, game_page, create_user_or_login, \
     telegram_login_callback, webapp_login_callback
from django.urls import path
from django.views.generic import TemplateView

urlpatterns = [
    path('api/game/', game_page, name='telegram_login_callback'),
    path('landing/', TemplateView.as_view(template_name="landing.html"), name='landing'),
    path('api/telegram_login_callback/', telegram_login_callback, name='telegram_login_callback'),
    path('api/create_user_or_login/', create_user_or_login, name='create_user_or_login'),
    path('api/webapp_login_callback/', webapp_login_callback, name='webapp_login_callback'),

    path('api/get-referral-link/', get_referral_link, name='get_referral_link'),
    path('api/leaderboards/', leaderboards, name='leaderboards'),

]
