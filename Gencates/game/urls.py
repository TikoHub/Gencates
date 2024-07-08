from django.urls import path
from .views import get_referral_link, register_with_referral, create_user_or_login, leaderboards, user_data, \
    game_page
from django.urls import path
from django.views.generic import TemplateView
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

urlpatterns = [
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/create_user_or_login/', create_user_or_login, name='create_user_or_login'),
    path('api/game/', game_page, name='game_page'),
    path('api/user_data/', user_data, name='user_data'),
    path('landing/', TemplateView.as_view(template_name="landing.html"), name='landing'),



    path('api/get-referral-link/', get_referral_link, name='get_referral_link'),
    path('api/create_user_or_login/', create_user_or_login, name='create_user_or_login'),
    path('api/leaderboards/', leaderboards, name='leaderboards'),

]
