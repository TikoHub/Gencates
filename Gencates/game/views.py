import asyncio
import json

from rest_framework import viewsets
from .models import Cat, UserProfile, Incubator, Storage, Crossbreeder, IncomeRoom, HibernationRoom, \
    TelegramUser, Tile, Building
from .serializers import CatSerializer, UserProfileSerializer, IncubatorSerializer, StorageSerializer, \
    CrossbreederSerializer, IncomeRoomSerializer, HibernationRoomSerializer
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login
from django.conf import settings
from django.contrib.auth.models import User
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from rest_framework.permissions import IsAuthenticated
import logging
import requests
from django.db import IntegrityError
import hmac
import hashlib
import time
from django.contrib.auth.decorators import login_required

from .utils import generate_referral_link

logger = logging.getLogger(__name__)
TELEGRAM_BOT_TOKEN = settings.TELEGRAM_TOKEN
CHANNEL_USERNAME = '@Gene_Cats'
CHAT_ID = '-1002243393664'


class CatViewSet(viewsets.ModelViewSet):
    queryset = Cat.objects.all()
    serializer_class = CatSerializer


class UserProfileViewSet(viewsets.ModelViewSet):
    queryset = UserProfile.objects.all()
    serializer_class = UserProfileSerializer


class IncubatorViewSet(viewsets.ModelViewSet):
    queryset = Incubator.objects.all()
    serializer_class = IncubatorSerializer

    @action(detail=True, methods=['post'])
    def spawn_cat(self, request, pk=None):
        incubator = self.get_object()
        incubator.spawn_cat()
        return Response({'status': 'cat spawned'})


class StorageViewSet(viewsets.ModelViewSet):
    queryset = Storage.objects.all()
    serializer_class = StorageSerializer


class CrossbreederViewSet(viewsets.ModelViewSet):
    queryset = Crossbreeder.objects.all()
    serializer_class = CrossbreederSerializer

    @action(detail=True, methods=['post'])
    def breed_cats(self, request, pk=None):
        crossbreeder = self.get_object()
        crossbreeder.breed_cats()
        return Response({'status': 'cats bred'})


@csrf_exempt
@api_view(['POST', 'GET'])
def create_user_or_login(request):
    if request.method == 'POST':
        telegram_user_id = request.data.get('telegram_user_id')
        username = request.data.get('username')
        referral_code = request.data.get('referral_code', None)

    elif request.method == 'GET':
        telegram_user_id = request.GET.get('telegram_user_id')
        username = request.GET.get('username')
        referral_code = request.GET.get('referral_code', None)

    try:
        logger.info(f"Received data - telegram_user_id: {telegram_user_id}, username: {username}, referral_code: {referral_code}")
    except OSError as e:
        logger.error(f"Error logging received data: {e}")
        return JsonResponse({'error': 'Internal server error while logging data'}, status=500)

    if not telegram_user_id:
        return JsonResponse({'error': 'Telegram user ID is required'}, status=400)

    try:
        telegram_user, created = TelegramUser.objects.get_or_create(
            user_id=telegram_user_id,
            defaults={'username': username}
        )

        if not created:
            if telegram_user.username != username:
                telegram_user.username = username
                telegram_user.save()
                logger.info(f"TelegramUser username updated to: {username}")

        user, created_user = User.objects.get_or_create(username=f'tg_{telegram_user_id}')
        logger.info(f"User - {user.username}, Created: {created_user}")

        user_profile, created_profile = UserProfile.objects.get_or_create(
            user=user,
            telegram_user=telegram_user,
            defaults={'tg_uid': str(telegram_user_id), 'referral_code': str(telegram_user_id)}
        )
        logger.info(f"UserProfile - {user_profile.user.username}, Created: {created_profile}")

        if created_profile:
            status = 'User profile created'

            if referral_code:
                try:
                    referrer = get_object_or_404(UserProfile, referral_code=referral_code)
                    user_profile.referred_by = referrer
                    user_profile.save()

                    referrer.referrals_count += 1
                    referrer.increase_level()
                    referrer.save()
                except Exception as e:
                    logger.error(f"Error processing referral code: {e}")

            green_tile, created = Tile.objects.get_or_create(type='Green', defaults={'production_speed': 1.0})
            user_profile.tiles.add(green_tile)
            user_profile.tiles.add(green_tile)
            user_profile.tiles.add(green_tile)
            user_profile.save()

            Building.objects.create(type='House', tile=user_profile.tiles.first())


        else:
            status = 'User logged in'

        request.session['telegram_user_id'] = telegram_user_id
        request.session.save()

        logger.info(f"Session saved - telegram_user_id: {telegram_user_id}")
        return redirect(f'/?telegram_user_id={telegram_user_id}')

    except Exception as e:
        logger.error(f"Error creating user profile: {e}")
        return JsonResponse({'error': f'Error creating user profile: {e}'}, status=500)


class IncomeRoomViewSet(viewsets.ModelViewSet):
    queryset = IncomeRoom.objects.all()
    serializer_class = IncomeRoomSerializer

    @action(detail=True, methods=['post'])
    def activate(self, request, pk=None):
        room = self.get_object()
        room.is_active = True
        room.save()
        return Response({'status': 'room activated'})

    @action(detail=True, methods=['post'])
    def deactivate(self, request, pk=None):
        room = self.get_object()
        room.is_active = False
        room.save()
        return Response({'status': 'room deactivated'})


class HibernationRoomViewSet(viewsets.ModelViewSet):
    queryset = HibernationRoom.objects.all()
    serializer_class = HibernationRoomSerializer

    @action(detail=True, methods=['post'])
    def activate(self, request, pk=None):
        room = self.get_object()
        room.is_active = True
        room.save()
        return Response({'status': 'room activated'})

    @action(detail=True, methods=['post'])
    def deactivate(self, request, pk=None):
        room = self.get_object()
        room.is_active = False
        room.save()
        return Response({'status': 'room deactivated'})


@api_view(['POST'])
@csrf_exempt
def check_subscription(request):
    telegram_user_id = request.data.get('telegram_user_id')

    if not telegram_user_id:
        return Response({'error': 'Telegram user ID not provided'}, status=400)

    try:
        telegram_user = TelegramUser.objects.get(user_id=telegram_user_id)
        user_profile = UserProfile.objects.get(telegram_user=telegram_user)
    except (TelegramUser.DoesNotExist, UserProfile.DoesNotExist):
        return Response({'error': 'Telegram user or user profile not found'}, status=404)

    url = f'https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getChatMember'
    params = {
        'chat_id': CHAT_ID,
        'user_id': telegram_user_id
    }

    try:
        response = requests.get(url, params=params)
        response_data = response.json()

        # Отладочная информация
        print(response_data)

        if response_data['ok']:
            status = response_data['result']['status']
            if status in ['member', 'administrator', 'creator']:

                if not user_profile.received_subscription_reward:
                    # Выдача земли
                    green_tile, created = Tile.objects.get_or_create(type='Green', defaults={'production_speed': 1.0})
                    user_profile.tiles.add(green_tile)
                    user_profile.received_subscription_reward = True
                    user_profile.save()

                return JsonResponse({'subscribed': True})
            else:
                return JsonResponse({'subscribed': False})
        else:
            error_description = response_data.get('description', 'No description')
            if 'PARTICIPANT_ID_INVALID' in error_description:
                return JsonResponse({'subscribed': False, 'error': 'User not found in chat'}, status=404)
            return JsonResponse({'error': 'Failed to get chat member info', 'description': error_description}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@api_view(['GET'])
def get_referral_link(request):
    telegram_user_id = request.query_params.get('telegram_user_id') or request.GET.get('telegram_user_id')
    if not telegram_user_id:
        return Response({'error': 'Telegram user ID not provided'}, status=400)

    # Находим профиль пользователя по telegram_user_id
    user_profile = get_object_or_404(UserProfile, telegram_user__user_id=telegram_user_id)

    bot_username = 'GeneCatsbot'  # замените на ваше имя бота
    referral_link = f"https://t.me/{bot_username}?start={user_profile.telegram_user.user_id}"
    return Response({'referral_link': referral_link})


@api_view(['POST'])
def register_with_referral(request):
    referral_code = request.data.get('referral_code')
    user = request.user
    if not user.is_authenticated or not referral_code:
        return Response({'error': 'Invalid request'}, status=400)

    referrer = get_object_or_404(UserProfile, referral_code=referral_code)
    user_profile = user.userprofile
    user_profile.referred_by = referrer
    user_profile.save()

    # Увеличение уровня у реферера и добавление монет
    referrer.coins += 100
    referrer.referrals_count += 1
    referrer.increase_level()  # Увеличение уровня
    referrer.save()

    user_profile.coins += 50
    forest_moggy = Cat.objects.get(name="Forest Moggy")
    user_profile.cats.add(forest_moggy)
    user_profile.save()

    return Response({'status': 'User registered with referral'})


@api_view(['GET'])
def leaderboards(request):
    # Получаем топ 100 игроков по уровню
    top_players = UserProfile.objects.order_by('-level')[:100]
    top_players_data = [
        {
            'username': profile.user.username,
            'level': profile.level,
            'telegram_user_id': profile.telegram_user_id,
        }
        for profile in top_players
    ]

    # Общее количество пользователей
    total_users = UserProfile.objects.count()

    # Получаем текущего пользователя
    telegram_user_id = request.query_params.get('telegram_user_id')
    if telegram_user_id:
        try:
            current_user_profile = UserProfile.objects.get(telegram_user_id=telegram_user_id)
            current_user_rank = UserProfile.objects.filter(level__gt=current_user_profile.level).count() + 1
        except UserProfile.DoesNotExist:
            current_user_profile = None
            current_user_rank = None
    else:
        current_user_profile = None
        current_user_rank = None

    return Response({
        'top_players': top_players_data,
        'total_users': total_users,
        'current_user': {
            'username': current_user_profile.user.username if current_user_profile else None,
            'level': current_user_profile.level if current_user_profile else None,
            'rank': current_user_rank,
        } if current_user_profile else None,
    })


@csrf_exempt
def game_page(request):
    if request.method == 'POST':
        data = json.loads(request.body.decode('utf-8'))  # Распаковываем данные из тела запроса
        telegram_user_id = data.get('telegram_user_id')

        if not telegram_user_id:
            return JsonResponse({'error': 'telegram_user_id is required'}, status=400)

        try:
            telegram_user = TelegramUser.objects.get(user_id=telegram_user_id)
            user_profile = UserProfile.objects.get(telegram_user=telegram_user)
            user = user_profile.user

            referral_link = generate_referral_link(user_profile)
            friends_needed, next_level = user_profile.get_next_level_info()

            data = {
                'username': user.username,
                'user_id': user.id,
                'level': user_profile.level,
                'CatyCoins': user_profile.CatyCoins,
                'telegram_user_id': telegram_user.user_id,
                'telegram_username': telegram_user.username,
                'referral_link': referral_link,
                'invited_friends_count': UserProfile.objects.filter(referred_by=user_profile).count(),
                'friends_needed_for_next_level': friends_needed,
                'next_level_referrals_needed': next_level,
                'received_subscription_reward': user_profile.received_subscription_reward
            }

            return JsonResponse(data)

        except TelegramUser.DoesNotExist:
            return JsonResponse({'error': 'TelegramUser does not exist'}, status=404)
        except UserProfile.DoesNotExist:
            return JsonResponse({'error': 'UserProfile does not exist'}, status=404)

    else:
        return JsonResponse({'error': 'Invalid request method'}, status=405)


@csrf_exempt
def telegram_login(request):
    data = request.GET
    bot_token = settings.TELEGRAM_TOKEN

    if verify_telegram_auth(data, bot_token):
        telegram_user_id = data.get('id')
        username = data.get('username')
        first_name = data.get('first_name', '')
        last_name = data.get('last_name', '')

        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        user, status = loop.run_until_complete(create_user_or_login(telegram_user_id, username, first_name, last_name))

        login(request, user)
        request.session['telegram_user_id'] = telegram_user_id
        request.session['username'] = username

        return redirect('/api/game')
    else:
        return JsonResponse({'error': 'Invalid Telegram authentication data'}, status=400)


def verify_telegram_auth(auth_data, bot_token):
    secret_key = hashlib.sha256(bot_token.encode()).digest()
    auth_data_check_string = '\n'.join([f'{k}={v}' for k, v in sorted(auth_data.items()) if k != 'hash'])
    hash_value = hmac.new(secret_key, auth_data_check_string.encode(), hashlib.sha256).hexdigest()
    return hash_value == auth_data.get('hash') and time.time() - int(auth_data.get('auth_date', 0)) < 86400


@login_required
def choose_fraction(request):
    if request.method == 'POST':
        fraction = request.POST.get('fraction')
        if fraction in ['Alchemists', 'Jewelers', 'Knights']:
            user_profile = UserProfile.objects.get(user=request.user)
            user_profile.fraction = fraction
            user_profile.save()
            return redirect('game')  # Перенаправление на страницу игры
    return render(request, 'choose_fraction.html')
