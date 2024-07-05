from django.urls import path
from .views import get_referral_link, register_with_referral, create_user_or_login, leaderboards

urlpatterns = [
    path('api/get-referral-link/', get_referral_link, name='get_referral_link'),
    path('api/create_user_or_login/', create_user_or_login, name='create_user_or_login'),
    path('api/leaderboards/', leaderboards, name='leaderboards'),

]
