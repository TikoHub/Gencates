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


    path('index/', TemplateView.as_view(template_name="index.html"), name='index'),
    path('about/', TemplateView.as_view(template_name="about.html"), name='about'),
    path('whatis/', TemplateView.as_view(template_name="whatis.html"), name='whatis'),
    path('catygold/', TemplateView.as_view(template_name="catygold.html"), name='catygold'),
    path('roadmap/', TemplateView.as_view(template_name="roadmap.html"), name='roadmap'),
    path('airdrop/', TemplateView.as_view(template_name="airdrop.html"), name='airdrop'),
    path('faq/', TemplateView.as_view(template_name="faq.html"), name='faq'),

    path('index_ru/', TemplateView.as_view(template_name="index_ru.html"), name='index_ru'),
    path('about_ru/', TemplateView.as_view(template_name="about_ru.html"), name='about_ru'),
    path('whatis_ru/', TemplateView.as_view(template_name="whatis_ru.html"), name='whatis_ru'),
    path('catygold_ru/', TemplateView.as_view(template_name="catygold_ru.html"), name='catygold_ru'),
    path('roadmap_ru/', TemplateView.as_view(template_name="roadmap_ru.html"), name='roadmap_ru'),
    path('airdrop_ru/', TemplateView.as_view(template_name="airdrop_ru.html"), name='airdrop_ru'),
    path('faq_ru/', TemplateView.as_view(template_name="faq_ru.html"), name='faq_ru'),
]
