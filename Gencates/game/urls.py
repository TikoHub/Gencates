from django.urls import path
from .views import get_referral_link, leaderboards, game_page, create_user_or_login, telegram_login, choose_fraction, \
        home, build_tile_view, build_or_upgrade_house_view, add_to_inventory, view_inventory, move_to_storage, \
        move_to_inventory, sell_cat, move_cat_to_storage, move_cat_to_inventory, add_cat_to_slot, get_building_slots, \
        remove_cat_from_slot, get_active_income_lifespan, remove_crowned_cat_from_active_income, add_crowned_cat_to_active_income

from django.views.generic import TemplateView

urlpatterns = [
    path('game/', game_page, name='game_page'),
    path('landing/', TemplateView.as_view(template_name="landing.html"), name='landing'),
    path('telegram_login/', telegram_login, name='telegram_login'),
    path('create_user_or_login/', create_user_or_login, name='create_user_or_login'),

    path('get-referral-link/', get_referral_link, name='get_referral_link'),
    path('leaderboards/', leaderboards, name='leaderboards'),
    path('choose_fraction/', choose_fraction, name='choose_fraction'),
    path('home/', home, name='home'),
    path('build_tile/', build_tile_view, name='build_tile'),
    path('build_or_upgrade_house/', build_or_upgrade_house_view, name='build_building'),
    path('add_cat_to_slot/', add_cat_to_slot, name='add_cat_to_slot'),
    path('get_building_slots/<int:building_id>/', get_building_slots, name='get_building_slots'),
    path('remove_cat_from_slot/', remove_cat_from_slot, name='remove_cat_from_slot'),

    path('remove_crowned_cat_from_active_income/', remove_crowned_cat_from_active_income, name='remove_crowned_cat_from_active_income'),
    path('add_crowned_cat_to_active_income/', add_crowned_cat_to_active_income, name='add_crowned_cat_to_active_income'),
    path('get_active_income_lifespan/<int:building_id>/', get_active_income_lifespan, name='get_active_income_lifespan'),

    path('add_item_to_inventory/', add_to_inventory, name='add_item_to_inventory'),
    path('view_inventory/', view_inventory, name='view_inventory'),
    path('move_to_storage/', move_to_storage, name='move_to_storage'),
    path('move_to_inventory/', move_to_inventory, name='move_to_inventory'),
    path('sell_cat/', sell_cat, name='sell_cat'),
    path('move_cat_to_storage/', move_cat_to_storage, name='move_cat_to_storage'),
    path('move_cat_to_inventory/', move_cat_to_inventory, name='move_cat_to_inventory'),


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
