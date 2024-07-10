from rest_framework import viewsets
from .models import Cat, UserProfile, Incubator, Storage, Crossbreeder, IncomeRoom, HibernationRoom, CatyCoin, \
    TelegramUser
from .serializers import CatSerializer, UserProfileSerializer, IncubatorSerializer, StorageSerializer, \
    CrossbreederSerializer, IncomeRoomSerializer, HibernationRoomSerializer, CatyCoinSerializer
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

    if not telegram_user_id or not username:
        return Response({'error': 'Telegram user ID and username are required'}, status=400)

    try:
        telegram_user, created = TelegramUser.objects.get_or_create(
            user_id=telegram_user_id,
            defaults={'username': username}
        )

        user, created_user = User.objects.get_or_create(username=username)
        user_profile, created_profile = UserProfile.objects.get_or_create(
            user=user,
            telegram_user=telegram_user,
            defaults={'tg_uid': str(telegram_user_id)}
        )

        if created_profile:
            status = 'User profile created'
        else:
            status = 'User logged in'

        # Сохранение данных в сессии
        request.session['telegram_user_id'] = telegram_user_id
        request.session['username'] = username
        request.session.save()  # Обязательно сохраняем сессию

        return Response({'status': status, 'telegram_user_id': telegram_user_id, 'username': username})

    except Exception as e:
        return Response({'error': f'Error creating user profile: {e}'}, status=500)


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
    user_profile = get_object_or_404(UserProfile, telegram_user__user_id=telegram_user_id)

    bot_username = 'GeneCatsBot'  # замените на ваше имя бота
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
    telegram_user_id = request.session.get('telegram_user_id')
    username = request.session.get('username')

    logger.info(f"Checking session: telegram_user_id={telegram_user_id}, username={username}")

    if not telegram_user_id or not username:
        logger.error(f"User not authenticated: telegram_user_id={telegram_user_id}, username={username}")
        return JsonResponse({'status': 'error', 'message': 'User not authenticated'}, status=400)

    try:
        telegram_user = TelegramUser.objects.get(user_id=telegram_user_id)
        user_profile = UserProfile.objects.get(telegram_user=telegram_user)
        user = user_profile.user

        # Повторный вход пользователя для обновления сессии
        login(request, user)
        request.session.save()  # Сохраняем сессию после входа
        logger.info(f"User {username} session updated and logged in")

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
        logger.info(f"Game data for user {username}: {data}")
        return JsonResponse(data)
    except TelegramUser.DoesNotExist:
        logger.error(f"Telegram user not found: {telegram_user_id}")
        return JsonResponse({'status': 'error', 'message': 'Telegram user not found'}, status=400)
    except UserProfile.DoesNotExist:
        logger.error(f"User profile not found: {telegram_user_id}")
        return JsonResponse({'status': 'error', 'message': 'User profile not found'}, status=400)




@csrf_exempt
def telegram_login_callback(request):
    print("Step 1: Entering telegram_login_callback")

    data = request.GET
    bot_token = settings.TELEGRAM_TOKEN
    print(f"Step 2: Received data - {data}")

    if verify_telegram_auth(data, bot_token):
        print("Step 3: Authentication successful")

        telegram_user_id = data.get('id')
        username = data.get('username')
        first_name = data.get('first_name', '')
        last_name = data.get('last_name', '')
        ref_id = data.get('ref', None)
        print(f"Step 4: Extracted data - telegram_user_id: {telegram_user_id}, username: {username}, ref_id: {ref_id}")

        telegram_user, created = TelegramUser.objects.get_or_create(
            user_id=telegram_user_id,
            defaults={'username': username, 'first_name': first_name, 'last_name': last_name}
        )
        print(f"Step 5: TelegramUser - {telegram_user}, Created: {created}")

        user, created = User.objects.get_or_create(username=username)
        print(f"Step 6: User - {user}, Created: {created}")

        user_profile, created = UserProfile.objects.get_or_create(user=user, telegram_user=telegram_user)
        print(f"Step 7: UserProfile - {user_profile}, Created: {created}")

        if ref_id and not user_profile.referred_by:
            try:
                referrer = UserProfile.objects.get(telegram_user__user_id=ref_id)
                user_profile.referred_by = referrer
                user_profile.save()

                referrer.coins += 100
                referrer.referrals_count += 1
                referrer.save()

                user_profile.coins += 50
                user_profile.save()
                print("Step 8: Referral processed")
            except UserProfile.DoesNotExist:
                print("Step 8: Referrer does not exist")
                pass

        # Set session data
        request.session['telegram_user_id'] = telegram_user_id
        request.session['username'] = username
        request.session.save()  # Обязательно сохраняем сессию

        # Войти пользователя в систему
        login(request, user)
        print("Step 9: User logged in")
        return redirect('/api/game/')
    else:
        print("Step 3: Authentication failed")
        return JsonResponse({'error': 'Invalid Telegram authentication data'}, status=400)


def verify_telegram_auth(auth_data, bot_token):
    secret_key = hashlib.sha256(bot_token.encode()).digest()
    auth_data_check_string = '\n'.join([f'{k}={v}' for k, v in sorted(auth_data.items()) if k != 'hash'])
    hash_value = hmac.new(secret_key, auth_data_check_string.encode(), hashlib.sha256).hexdigest()
    return hash_value == auth_data.get('hash') and time.time() - int(auth_data.get('auth_date', 0)) < 86400


@csrf_exempt
@api_view(['POST'])
def webapp_login_callback(request):
    logger.info("Step 1: Entering webapp_login_callback")
    data = request.data
    logger.info(f"Step 2: Received data - {data}")

    bot_token = settings.TELEGRAM_TOKEN

    if verify_telegram_auth(data, bot_token):
        logger.info("Step 3: Authentication successful")
        telegram_user_id = data.get('id')
        username = data.get('username')
        first_name = data.get('first_name', '')
        last_name = data.get('last_name', '')
        ref_id = data.get('ref', None)

        logger.info(f"Step 4: Extracted data - telegram_user_id: {telegram_user_id}, username: {username}, ref_id: {ref_id}")

        telegram_user, created = TelegramUser.objects.get_or_create(
            user_id=telegram_user_id,
            defaults={'username': username, 'first_name': first_name, 'last_name': last_name}
        )
        logger.info(f"Step 5: TelegramUser - {telegram_user}, Created: {created}")

        user, created = User.objects.get_or_create(username=username)
        logger.info(f"Step 6: User - {user}, Created: {created}")

        user_profile, created = UserProfile.objects.get_or_create(user=user, telegram_user=telegram_user)
        logger.info(f"Step 7: UserProfile - {user_profile}, Created: {created}")

        if ref_id:
            referrer = UserProfile.objects.filter(telegram_user__user_id=ref_id).first()
            if referrer:
                user_profile.referred_by = referrer
                referrer.coins += 100
                referrer.referrals_count += 1
                referrer.increase_level()
                referrer.save()

                user_profile.coins += 50
                forest_moggy = Cat.objects.get(name="Forest Moggy")
                user_profile.cats.add(forest_moggy)
                user_profile.save()
                logger.info(f"Step 8: Referral processed for referrer - {referrer}")

        login(request, user)
        request.session['telegram_user_id'] = telegram_user_id
        request.session['username'] = username

        logger.info("Step 9: User logged in")
        return redirect('/api/game/')
    else:
        logger.error("Invalid Telegram authentication data")
        return JsonResponse({'error': 'Invalid Telegram authentication data'}, status=400)



