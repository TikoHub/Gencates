from django.urls import path
from .views import get_referral_link, register_with_referral, create_or_get_user

urlpatterns = [
    path('api/get-referral-link/', get_referral_link, name='get_referral_link'),
    path('api/create_or_get_user/', create_or_get_user, name='create_or_get_user'),

]
