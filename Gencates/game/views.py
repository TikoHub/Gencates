from rest_framework import viewsets
from .models import Cat, UserProfile, Incubator, Storage, Crossbreeder, IncomeRoom, HibernationRoom, CatyCoin, TelegramUser
from .serializers import CatSerializer, UserProfileSerializer, IncubatorSerializer, StorageSerializer, \
    CrossbreederSerializer, IncomeRoomSerializer, HibernationRoomSerializer, CatyCoinSerializer
from rest_framework.decorators import action
from rest_framework.response import Response
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login
from .forms import LoginForm
from django.conf import settings
from django.contrib.auth.models import User
from rest_framework.decorators import api_view
from django.shortcuts import get_object_or_404
import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import logging
import requests
from django.db import IntegrityError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import permission_classes
import hashlib
import hmac
import time

logger = logging.getLogger(__name__)
TELEGRAM_BOT_TOKEN = settings.TELEGRAM_TOKEN
CHANNEL_USERNAME = '@Gene_Cats'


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
@api_view(['POST'])
def create_user_or_login(request):
    telegram_user_id = request.data.get('telegram_user_id')
    username = request.data.get('username')
    first_name = request.data.get('first_name')
    last_name = request.data.get('last_name')

    if not telegram_user_id or not username:
        return Response({'error': 'Telegram user ID and username are required'}, status=400)

    try:
        # Проверяем, существует ли TelegramUser с данным telegram_user_id
        telegram_user, created = TelegramUser.objects.get_or_create(
            user_id=telegram_user_id,
            defaults={'username': username, 'first_name': first_name, 'last_name': last_name}
        )

        # Проверяем, существует ли UserProfile для данного TelegramUser
        try:
            user_profile = UserProfile.objects.get(telegram_user=telegram_user)
            user = user_profile.user
            status = 'User logged in'
        except UserProfile.DoesNotExist:
            # Проверяем, существует ли User с данным username
            user, created_user = User.objects.get_or_create(username=username)
            if created_user:
                user_profile = UserProfile.objects.create(
                    user=user,
                    telegram_user=telegram_user,
                    tg_uid=str(telegram_user_id)  # Сохраняем telegram_user_id как строку
                )
                status = 'User profile created'
            else:
                user_profile = UserProfile.objects.create(
                    user=user,
                    telegram_user=telegram_user,
                    tg_uid=str(telegram_user_id)  # Сохраняем telegram_user_id как строку
                )
                status = 'User profile created with existing user'

    except IntegrityError as e:
        return Response({'error': f'Error creating user profile: {e}'}, status=500)

    # Генерируем JWT токен
    refresh = RefreshToken.for_user(user)
    return Response({
        'status': status,
        'user_profile': user_profile.id,
        'refresh': str(refresh),
        'access': str(refresh.access_token),
    })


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


class CatyCoinViewSet(viewsets.ModelViewSet):
    queryset = CatyCoin.objects.all()
    serializer_class = CatyCoinSerializer

    @action(detail=True, methods=['post'])
    def add_coins(self, request, pk=None):
        coin = self.get_object()
        amount = request.data.get('amount', 0)
        coin.balance += int(amount)
        coin.save()
        return Response({'status': 'coins added', 'new_balance': coin.balance})

    @action(detail=True, methods=['post'])
    def subtract_coins(self, request, pk=None):
        coin = self.get_object()
        amount = request.data.get('amount', 0)
        coin.balance -= int(amount)
        coin.save()
        return Response({'status': 'coins subtracted', 'new_balance': coin.balance})


def check_subscription(user_id):
    url = f'https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getChatMember'
    payload = {
        'chat_id': CHANNEL_USERNAME,
        'user_id': user_id
    }
    response = requests.get(url, params=payload)
    data = response.json()

    if data['ok']:
        status = data['result']['status']
        return status in ['member', 'administrator', 'creator']
    return False



@api_view(['GET'])
def get_referral_link(request):
    telegram_user_id = request.query_params.get('telegram_user_id', None)
    if telegram_user_id is None:
        return Response({'error': 'Telegram user ID not provided'}, status=400)

    # Находим профиль пользователя по telegram_user_id
    user_profile = get_object_or_404(UserProfile, telegram_user_id=telegram_user_id)

    domain = 'https://genecats.com'
    referral_link = f"{domain}/register?ref={user_profile.referral_code}"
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


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_data(request):
    user = request.user
    try:
        user_profile = user.userprofile
        telegram_user = user_profile.telegram_user
        referral_link = f"{request.build_absolute_uri('/register/')}?referral_code={user_profile.referral_code}"

        # Подсчет количества приглашенных друзей
        invited_friends_count = UserProfile.objects.filter(referred_by=user_profile).count()

        data = {
            'username': user.username,
            'user_id': user.id,
            'level': user_profile.level,
            'coins': user_profile.coins,
            'telegram_user_id': telegram_user.user_id,
            'telegram_username': telegram_user.username,
            'referral_link': referral_link,
            'invited_friends_count': invited_friends_count
        }
        return Response(data)
    except UserProfile.DoesNotExist:
        return Response({'error': 'User profile does not exist'}, status=404)


def verify_telegram_auth(auth_data):
    bot_token = '7326231282:AAEnRs_eL8kCeWOyUoIjeOu3bWkpta32ryU'
    secret_key = hashlib.sha256(bot_token.encode()).digest()

    auth_data_check_string = '\n'.join([f'{k}={v}' for k, v in sorted(auth_data.items()) if k != 'hash'])
    hash_value = hmac.new(secret_key, auth_data_check_string.encode(), hashlib.sha256).hexdigest()

    return hash_value == auth_data.get('hash') and time.time() - int(auth_data.get('auth_date', 0)) < 86400


@csrf_exempt
def game_page(request):
    auth_data = request.GET
    required_params = ['id', 'username', 'hash', 'auth_date']
    missing_params = [param for param in required_params if param not in auth_data]

    if missing_params:
        logger.error(f"Missing parameters: {', '.join(missing_params)}")
        return JsonResponse({'status': 'error', 'message': f'Missing parameters: {", ".join(missing_params)}'}, status=400)

    if verify_telegram_auth(auth_data):
        user_id = auth_data.get('id')
        username = auth_data.get('username')
        first_name = auth_data.get('first_name', '')
        last_name = auth_data.get('last_name', '')

        telegram_user, created = TelegramUser.objects.get_or_create(
            user_id=user_id,
            defaults={'username': username, 'first_name': first_name, 'last_name': last_name}
        )

        try:
            user_profile = UserProfile.objects.get(telegram_user=telegram_user)
            user = user_profile.user
        except UserProfile.DoesNotExist:
            user, created_user = User.objects.get_or_create(username=username)
            if created_user:
                user_profile = UserProfile.objects.create(
                    user=user,
                    telegram_user=telegram_user,
                    tg_uid=str(user_id)
                )
            else:
                user_profile = UserProfile.objects.create(
                    user=user,
                    telegram_user=telegram_user,
                    tg_uid=str(user_id)
                )

        login(request, user)
        referral_link = f"{request.build_absolute_uri('/register/')}?referral_code={user_profile.referral_code}"
        data = {
            'username': user.username,
            'user_id': user.id,
            'level': user_profile.level,
            'coins': user_profile.coins,
            'telegram_user_id': telegram_user.user_id,
            'telegram_username': telegram_user.username,
            'referral_link': referral_link,
            'invited_friends_count': UserProfile.objects.filter(referred_by=user_profile).count()
        }
        return JsonResponse(data)
    else:
        logger.error("Invalid Telegram authentication data")
        return JsonResponse({'status': 'error', 'message': 'Invalid Telegram authentication data'}, status=400)


