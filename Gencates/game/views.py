import asyncio
import json

from django.utils import timezone
from rest_framework import viewsets
from .models import Cat, UserProfile, Incubator, Storage, Crossbreeder, IncomeRoom, HibernationRoom, \
    TelegramUser, Tile, Building, Inventory, InventoryItem, StorageItem, CrossbreederSlot, CrownedCat, ActiveIncomeSlot, \
    RoomSlot, Room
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
            create_initial_tiles(user_profile)
            create_initial_inventory(user_profile)

            if referral_code:
                try:
                    referrer = get_object_or_404(UserProfile, referral_code=referral_code)
                    user_profile.referred_by = referrer
                    user_profile.save()

                    referrer.referrals_count += 1
                    referrer.save()

                    referrer.increase_level()
                except Exception as e:
                    logger.error(f"Error processing referral code: {e}")

        request.session['telegram_user_id'] = telegram_user_id
        request.session.save()

        if created_profile:
            logger.info(f"Session saved - telegram_user_id: {telegram_user_id}")
            return redirect(f'/api/choose_fraction/?telegram_user_id={telegram_user_id}')
        else:
            logger.info(f"Session saved - telegram_user_id: {telegram_user_id}")
            return redirect(f'/api/home/?telegram_user_id={telegram_user_id}')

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


@csrf_exempt
def check_subscription(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            telegram_user_id = data.get('telegram_user_id')
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON'}, status=400)
    else:  # GET method
        telegram_user_id = request.GET.get('telegram_user_id')

    if not telegram_user_id:
        return JsonResponse({'error': 'Telegram user ID is required'}, status=400)

    url = f'https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getChatMember'
    params = {
        'chat_id': CHAT_ID,
        'user_id': telegram_user_id
    }

    try:
        response = requests.get(url, params=params)
        response_data = response.json()

        if response_data['ok']:
            status = response_data['result']['status']
            if status in ['member', 'administrator', 'creator']:
                telegram_user = TelegramUser.objects.get(user_id=telegram_user_id)
                user_profile = UserProfile.objects.get(telegram_user=telegram_user)

                if not user_profile.received_subscription_reward:
                    lawn_tile = Tile.objects.create(type='Green', production_speed=1.0, owner=user_profile)

                    user_profile.received_subscription_reward = True
                    user_profile.save()

                return JsonResponse({'subscribed': True})
            else:
                return JsonResponse({'subscribed': False})
        else:
            error_description = response_data.get('description', 'No description')
            if 'PARTICIPANT_ID_INVALID' in error_description:
                return JsonResponse({'subscribed': False, 'error': 'User not found in chat'}, status=404)
            return JsonResponse({'error': 'Failed to get chat member info', 'description': error_description},
                                status=400)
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


@csrf_exempt
@api_view(['POST'])
def choose_fraction(request):
    if request.method == 'POST':
        data = json.loads(request.body.decode('utf-8'))
        telegram_user_id = data.get('telegram_user_id')
        fraction = data.get('fraction')

        if not telegram_user_id or not fraction:
            return JsonResponse({'error': 'telegram_user_id and fraction are required'}, status=400)

        try:
            telegram_user = TelegramUser.objects.get(user_id=telegram_user_id)
            user_profile = UserProfile.objects.get(telegram_user=telegram_user)
            user_profile.fraction = fraction
            user_profile.save()

            return redirect(f'/home/?telegram_user_id={telegram_user_id}')

        except TelegramUser.DoesNotExist:
            return JsonResponse({'error': 'TelegramUser does not exist'}, status=404)
        except UserProfile.DoesNotExist:
            return JsonResponse({'error': 'UserProfile does not exist'}, status=404)

    else:
        return JsonResponse({'error': 'Invalid request method'}, status=405)



@csrf_exempt
@api_view(['POST'])
def home(request):
    if request.method == 'POST':
        data = json.loads(request.body.decode('utf-8'))  # Распаковываем данные из тела запроса
        telegram_user_id = data.get('telegram_user_id')

        if not telegram_user_id:
            return JsonResponse({'error': 'telegram_user_id is required'}, status=400)

        try:
            telegram_user = TelegramUser.objects.get(user_id=telegram_user_id)
            user_profile = UserProfile.objects.get(telegram_user=telegram_user)
            user = user_profile.user


            # Получение информации о плитках и зданиях
            tiles = user_profile.tiles.all()
            tiles_data = [{'id': tile.id, 'type': tile.type, 'production_speed': tile.production_speed} for tile in tiles]

            buildings = Building.objects.filter(tile__owner=user_profile)
            buildings_data = [{'name': building.name, 'tile_id': building.tile.id} for building in buildings]

            data = {
                'CatyCoins': user_profile.CatyCoins,
                'telegram_user_id': telegram_user.user_id,
                'rocks': user_profile.rocks,
                'woods': user_profile.woods,
                'amethysts': user_profile.amethysts,
                'tiles': tiles_data,
                'buildings': buildings_data,
                'fraction': user_profile.fraction
            }

            return JsonResponse(data)

        except TelegramUser.DoesNotExist:
            return JsonResponse({'error': 'TelegramUser does not exist'}, status=404)
        except UserProfile.DoesNotExist:
            return JsonResponse({'error': 'UserProfile does not exist'}, status=404)

    else:
        return JsonResponse({'error': 'Invalid request method'}, status=405)


def create_initial_tiles(user_profile):
    initial_positions = [
        {'type': 'Green', 'position': 1, 'status': 'active'},
        {'type': 'Green', 'position': 2, 'status': 'active'},
        {'type': 'Green', 'position': 3, 'status': 'active'},
    ] + [
        {'type': 'Green', 'position': i, 'status': 'inactive'} for i in range(4, 18)
    ] + [
        {'type': 'Blue', 'position': i, 'status': 'inactive'} for i in range(18, 34)
    ] + [
        {'type': 'Violet', 'position': i, 'status': 'inactive'} for i in range(34, 48)
    ]

    for tile_data in initial_positions:
        Tile.objects.create(owner=user_profile, **tile_data)

    if user_profile.received_subscription_reward:
        tile_4 = Tile.objects.get(owner=user_profile, position=4)
        tile_4.status = 'active'
        tile_4.save()

    # Создаем building на тайле с позицией 1
    tile_1 = Tile.objects.get(owner=user_profile, position=1)
    if not Building.objects.filter(tile=tile_1).exists():
        Building.objects.create(name='House', tile=tile_1)

    # Обновляем соседние позиции
    for tile in Tile.objects.filter(owner=user_profile, status='active'):
        update_adjacent_tiles(user_profile, tile.position)


def create_initial_inventory(user_profile):
    inventory, created = Inventory.objects.get_or_create(user_profile=user_profile)
    initial_items = [
        {'cat': Cat.objects.get(name='Forest Moggy'), 'quantity': 2, 'slot': 1},
        {'cat': Cat.objects.get(name='Desert Moggy'), 'quantity': 2, 'slot': 2},
    ]
    for item_data in initial_items:
        InventoryItem.objects.create(inventory=inventory, **item_data)


def update_adjacent_tiles(user_profile, position):
    adjacent_positions = get_adjacent_positions(position)
    for pos, required_positions in adjacent_positions.items():
        tile = Tile.objects.filter(owner=user_profile, position=pos).first()
        if tile and tile.status == 'inactive':
            if all(Tile.objects.filter(owner=user_profile, position=req_pos, status='active').exists() for req_pos in required_positions):
                tile.status = 'translucent'
                tile.save()


def get_adjacent_positions(position):
    adjacent_mapping = {
        4: [1],
        5: [1],
        6: [2, 3],
        7: [4, 3],
        8: [4, 5],
        9: [2, 5],
        10: [1, 2, 3, 4, 5, 6, 7, 8, 9],
        11: [1, 2, 3, 4, 5, 6, 7, 8, 9],
        12: [1, 2, 3, 4, 5, 6, 7, 8, 9],
        13: [1, 2, 3, 4, 5, 6, 7, 8, 9],
        14: [1, 2, 3, 4, 5, 6, 7, 8, 9],
        15: [1, 2, 3, 4, 5, 6, 7, 8, 9],
        16: [1, 2, 3, 4, 5, 6, 7, 8, 9],
        17: [1, 2, 3, 4, 5, 6, 7, 8, 9],
        18: [10, 11, 12, 13, 14, 15, 16, 17],
        19: [10, 11, 12, 13, 14, 15, 16, 17],
        20: [10, 11, 12, 13, 14, 15, 16, 17],
        21: [10, 11, 12, 13, 14, 15, 16, 17],
        22: [10, 11, 12, 13, 14, 15, 16, 17],
        23: [10, 11, 12, 13, 14, 15, 16, 17],
        24: [18, 19, 20, 21, 22, 23],
        25: [18, 19, 20, 21, 22, 23],
        26: [18, 19, 20, 21, 22, 23],
        27: [18, 19, 20, 21, 22, 23],
        28: [18, 19, 20, 21, 22, 23],
        29: [18, 19, 20, 21, 22, 23],
        30: [18, 19, 20, 21, 22, 23],
        31: [18, 19, 20, 21, 22, 23],
        32: [24, 25, 26, 27, 28, 29, 30, 31],
        33: [24, 25, 26, 27, 28, 29, 30, 31],
        34: [32, 33],
        35: [32, 33],
        36: [32, 33],
        37: [32, 33],
        38: [32, 33],
        39: [32, 33],
        40: [32, 33],
        41: [32, 33],
        42: [34, 35, 36, 37, 38, 39, 40, 41],
        43: [34, 35, 36, 37, 38, 39, 40, 41],
        44: [34, 35, 36, 37, 38, 39, 40, 41],
        45: [34, 35, 36, 37, 38, 39, 40, 41],
        46: [34, 35, 36, 37, 38, 39, 40, 41],
        47: [34, 35, 36, 37, 38, 39, 40, 41],
    }
    return adjacent_mapping


def build_tile(user_profile, tile_position, cost):
    if user_profile.rocks < cost:
        return JsonResponse({'error': 'Not enough rocks'}, status=400)

    user_profile.rocks -= cost
    user_profile.save()

    # Определяем тип тайла по позиции
    if tile_position <= 17:
        tile_type = 'Green'
    elif tile_position <= 33:
        tile_type = 'Blue'
    else:
        tile_type = 'Violet'

    tile = Tile.objects.create(type=tile_type, production_speed=1.0, position=tile_position, owner=user_profile, status='active')
    return tile


def build_building(user_profile, tile_id, building_name, cost):
    try:
        tile = Tile.objects.get(id=tile_id, owner=user_profile)
    except Tile.DoesNotExist:
        return JsonResponse({'error': 'Tile does not exist or does not belong to the user'}, status=404)

    if user_profile.woods < cost:
        return JsonResponse({'error': 'Not enough woods'}, status=400)

    user_profile.woods -= cost
    user_profile.save()

    building = Building.objects.create(name=building_name, tile=tile)
    return building


@csrf_exempt
@api_view(['POST'])
def build_tile_view(request):
    data = json.loads(request.body.decode('utf-8'))
    user_profile_id = data.get('user_profile_id')
    position = data.get('tile_position')

    if not user_profile_id or not position:
        return JsonResponse({'error': 'user_profile_id and tile_position are required'}, status=400)

    try:
        user_profile = UserProfile.objects.get(id=user_profile_id)

        # Проверка на существование тайла в указанной позиции
        tile = Tile.objects.filter(owner=user_profile, position=position).first()
        if not tile or tile.status != 'translucent':
            return JsonResponse({'error': 'Invalid position or tile is not translucent'}, status=400)

        # Определение типа тайла в зависимости от позиции
        if position <= 17:
            tile_type = 'Green'
            cost = 10
        elif 18 <= position <= 33:
            tile_type = 'Blue'
            cost = 20
        else:
            tile_type = 'Violet'
            cost = 30

        # Проверка на ресурсы
        if user_profile.rocks < cost:
            return JsonResponse({'error': 'Not enough rocks'}, status=400)

        # Списание ресурсов
        user_profile.rocks -= cost
        user_profile.save()

        tile.type = tile_type
        tile.status = 'active'
        tile.save()

        # Обновление соседних тайлов
        update_adjacent_tiles(user_profile, position)

        return JsonResponse({'success': True, 'tile': {'position': tile.position, 'type': tile.type, 'status': tile.status}})

    except UserProfile.DoesNotExist:
        return JsonResponse({'error': 'UserProfile does not exist'}, status=404)


@csrf_exempt
@api_view(['POST'])
def build_or_upgrade_house_view(request):
    data = json.loads(request.body.decode('utf-8'))
    user_profile_id = data.get('user_profile_id')
    tile_position = data.get('tile_position')

    if not user_profile_id or not tile_position:
        return JsonResponse({'error': 'user_profile_id and tile_position are required'}, status=400)

    try:
        user_profile = UserProfile.objects.get(id=user_profile_id)

        # Проверка на существование тайла в указанной позиции
        tile = Tile.objects.filter(owner=user_profile, position=tile_position, status='active').first()
        if not tile:
            return JsonResponse({'error': 'Invalid position or tile is not active'}, status=400)

        # Проверка на наличие уже существующего здания на тайле
        building = Building.objects.filter(tile=tile).first()
        if building:
            if building.level >= 2:
                return JsonResponse({'error': 'Building is already at the maximum level'}, status=400)

            required_woods = 20 if building.level == 1 else 10

            if user_profile.woods < required_woods:
                return JsonResponse({'error': f'Not enough woods. Required: {required_woods}'}, status=400)

            # Улучшаем здание
            user_profile.woods -= required_woods
            user_profile.save()

            building.level += 1
            building.production_speed *= 1.2  # Пример улучшения производительности
            building.save()
            message = 'Building upgraded'
        else:
            required_woods = 10

            if user_profile.woods < required_woods:
                return JsonResponse({'error': 'Not enough woods. Required: 10'}, status=400)

            # Списываем ресурсы
            user_profile.woods -= required_woods
            user_profile.save()

            # Строим новое здание
            building = Building.objects.create(name='House', tile=tile, production_speed=1.0)
            message = 'Building created'

        return JsonResponse({'success': True, 'message': message,
                             'building': {'id': building.id, 'name': building.name, 'level': building.level,
                                          'tile': tile.position}})

    except UserProfile.DoesNotExist:
        return JsonResponse({'error': 'UserProfile does not exist'}, status=404)
    except Tile.DoesNotExist:
        return JsonResponse({'error': 'Tile does not exist'}, status=404)


@csrf_exempt
def add_to_inventory(request):
    if request.method == 'POST':
        data = json.loads(request.body.decode('utf-8'))
        user_profile_id = data.get('user_profile_id')
        cat_id = data.get('cat_id')
        quantity = data.get('quantity', 1)

        if not user_profile_id or not cat_id:
            return JsonResponse({'error': 'user_profile_id and cat_id are required'}, status=400)

        try:
            inventory = Inventory.objects.get(user_profile__id=user_profile_id)
            cat = Cat.objects.get(id=cat_id)

            # Проверка на наличие кота в инвентаре
            existing_item = InventoryItem.objects.filter(inventory=inventory, cat=cat).first()

            if existing_item:
                if existing_item.quantity + quantity <= 999:
                    existing_item.quantity += quantity
                    existing_item.save()
                else:
                    return JsonResponse({'error': 'Exceeds max stack size of 999'}, status=400)
            else:
                # Находим свободный слот
                used_slots = InventoryItem.objects.filter(inventory=inventory).values_list('slot', flat=True)
                free_slots = [slot for slot in range(1, 16) if slot not in used_slots]

                if free_slots:
                    InventoryItem.objects.create(inventory=inventory, cat=cat, quantity=quantity, slot=free_slots[0])
                else:
                    return JsonResponse({'error': 'No free slots available'}, status=400)

            return JsonResponse({'success': True})
        except Inventory.DoesNotExist:
            return JsonResponse({'error': 'Inventory does not exist'}, status=404)
        except Cat.DoesNotExist:
            return JsonResponse({'error': 'Cat does not exist'}, status=404)

    return JsonResponse({'error': 'Invalid request method'}, status=405)


@api_view(['POST'])
def view_inventory(request):
    telegram_user_id = request.data.get('telegram_user_id')

    if not telegram_user_id:
        return JsonResponse({'error': 'telegram_user_id is required'}, status=400)

    try:
        telegram_user = TelegramUser.objects.get(user_id=telegram_user_id)
        user_profile = UserProfile.objects.get(telegram_user=telegram_user)
        inventory = Inventory.objects.get(user_profile=user_profile)

        items = inventory.items.all().order_by('slot')
        items_data = [
            {'slot': item.slot, 'item_type': item.item_type, 'item_name': item.item_name, 'quantity': item.quantity} for
            item in items]

        return JsonResponse({'items': items_data})

    except TelegramUser.DoesNotExist:
        return JsonResponse({'error': 'TelegramUser does not exist'}, status=404)
    except UserProfile.DoesNotExist:
        return JsonResponse({'error': 'UserProfile does not exist'}, status=404)
    except Inventory.DoesNotExist:
        return JsonResponse({'error': 'Inventory does not exist'}, status=404)


@csrf_exempt
def move_to_storage(request):
    if request.method == 'POST':
        data = json.loads(request.body.decode('utf-8'))
        telegram_user_id = data.get('telegram_user_id')
        cat_name = data.get('cat_name')
        quantity = data.get('quantity', 1)

        if not telegram_user_id or not cat_name:
            return JsonResponse({'error': 'telegram_user_id and cat_name are required'}, status=400)

        try:
            telegram_user = TelegramUser.objects.get(user_id=telegram_user_id)
            user_profile = UserProfile.objects.get(telegram_user=telegram_user)
            inventory = Inventory.objects.get(user_profile=user_profile)
            storage = Storage.objects.get(user_profile=user_profile)
            cat = Cat.objects.get(name=cat_name)

            # Проверка наличия кота в инвентаре
            inventory_item = InventoryItem.objects.filter(inventory=inventory, cat=cat).first()
            if not inventory_item or inventory_item.quantity < quantity:
                return JsonResponse({'error': 'Not enough cats in inventory'}, status=400)

            # Перемещение котов в хранилище
            inventory_item.quantity -= quantity
            if inventory_item.quantity == 0:
                inventory_item.delete()
            else:
                inventory_item.save()

            storage_item, created = StorageItem.objects.get_or_create(
                storage=storage, cat=cat, defaults={'quantity': 0, 'slot': get_empty_slot(storage)})
            storage_item.quantity += quantity
            storage_item.save()

            return JsonResponse({'success': 'Cats moved to storage'})
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    else:
        return JsonResponse({'error': 'Invalid request method'}, status=405)


@csrf_exempt
def move_to_inventory(request):
    if request.method == 'POST':
        data = json.loads(request.body.decode('utf-8'))
        telegram_user_id = data.get('telegram_user_id')
        cat_name = data.get('cat_name')
        quantity = data.get('quantity', 1)

        if not telegram_user_id or not cat_name:
            return JsonResponse({'error': 'telegram_user_id and cat_name are required'}, status=400)

        try:
            telegram_user = TelegramUser.objects.get(user_id=telegram_user_id)
            user_profile = UserProfile.objects.get(telegram_user=telegram_user)
            inventory = Inventory.objects.get(user_profile=user_profile)
            storage = Storage.objects.get(user_profile=user_profile)
            cat = Cat.objects.get(name=cat_name)

            # Проверка наличия кота в хранилище
            storage_item = StorageItem.objects.filter(storage=storage, cat=cat).first()
            if not storage_item or storage_item.quantity < quantity:
                return JsonResponse({'error': 'Not enough cats in storage'}, status=400)

            # Перемещение котов в инвентарь
            storage_item.quantity -= quantity
            if storage_item.quantity == 0:
                storage_item.delete()
            else:
                storage_item.save()

            inventory_item, created = InventoryItem.objects.get_or_create(
                inventory=inventory, cat=cat, defaults={'quantity': 0, 'slot': get_empty_slot(inventory)})
            inventory_item.quantity += quantity
            inventory_item.save()

            return JsonResponse({'success': 'Cats moved to inventory'})
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    else:
        return JsonResponse({'error': 'Invalid request method'}, status=405)


def get_empty_slot(container):
    if isinstance(container, Inventory):
        used_slots = InventoryItem.objects.filter(inventory=container).values_list('slot', flat=True)
    elif isinstance(container, Storage):
        used_slots = StorageItem.objects.filter(storage=container).values_list('slot', flat=True)

    all_slots = set(range(1, 25))  # Assuming 24 slots in both inventory and storage
    available_slots = all_slots - set(used_slots)
    return available_slots.pop() if available_slots else None


@csrf_exempt
def sell_cat(request):
    if request.method == 'POST':
        data = json.loads(request.body.decode('utf-8'))
        telegram_user_id = data.get('telegram_user_id')
        cat_name = data.get('cat_name')
        quantity = data.get('quantity', 1)

        if not telegram_user_id or not cat_name:
            return JsonResponse({'error': 'telegram_user_id and cat_name are required'}, status=400)

        try:
            telegram_user = TelegramUser.objects.get(user_id=telegram_user_id)
            user_profile = UserProfile.objects.get(telegram_user=telegram_user)
            storage = Storage.objects.get(user_profile=user_profile)
            cat = Cat.objects.get(name=cat_name)

            # Проверка наличия кота в хранилище
            storage_item = StorageItem.objects.filter(storage=storage, cat=cat).first()
            if not storage_item or storage_item.quantity < quantity:
                return JsonResponse({'error': 'Not enough cats in storage'}, status=400)

            # Удаление котов из хранилища и начисление монет
            storage_item.quantity -= quantity
            if storage_item.quantity == 0:
                storage_item.delete()
            else:
                storage_item.save()

            user_profile.CatyCoins += quantity * 10  # Temporary pricing logic
            user_profile.save()

            return JsonResponse({'success': 'Cats sold'})
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    else:
        return JsonResponse({'error': 'Invalid request method'}, status=405)


@csrf_exempt
@api_view(['POST'])
def move_cat_to_storage(request):
    data = request.data
    user_profile_id = data.get('user_profile_id')
    cat_id = data.get('cat_id')
    quantity = data.get('quantity', 1)

    if not user_profile_id or not cat_id:
        return JsonResponse({'error': 'User profile ID and cat ID are required.'}, status=400)

    try:
        user_profile = UserProfile.objects.get(id=user_profile_id)
        inventory = Inventory.objects.get(user_profile=user_profile)
        cat = Cat.objects.get(id=cat_id)
        inventory_item = InventoryItem.objects.get(inventory=inventory, cat=cat)

        if inventory_item.quantity < quantity:
            return JsonResponse({'error': 'Not enough cats in inventory.'}, status=400)

        storage, created = Storage.objects.get_or_create(user_profile=user_profile)
        storage_item, created = StorageItem.objects.get_or_create(storage=storage, cat=cat, defaults={'quantity': 0, 'slot': 1})

        # Decrease quantity in inventory
        inventory_item.quantity -= quantity
        if inventory_item.quantity == 0:
            inventory_item.delete()
        else:
            inventory_item.save()

        # Increase quantity in storage
        storage_item.quantity += quantity
        storage_item.save()

        return JsonResponse({'success': 'Cat moved to storage successfully.'})

    except UserProfile.DoesNotExist:
        return JsonResponse({'error': 'User profile not found.'}, status=404)
    except Inventory.DoesNotExist:
        return JsonResponse({'error': 'Inventory not found.'}, status=404)
    except Cat.DoesNotExist:
        return JsonResponse({'error': 'Cat not found.'}, status=404)
    except InventoryItem.DoesNotExist:
        return JsonResponse({'error': 'Cat not found in inventory.'}, status=404)


@csrf_exempt
@api_view(['POST'])
def move_cat_to_inventory(request):
    data = request.data
    user_profile_id = data.get('user_profile_id')
    cat_id = data.get('cat_id')
    quantity = data.get('quantity', 1)

    if not user_profile_id or not cat_id:
        return JsonResponse({'error': 'User profile ID and cat ID are required.'}, status=400)

    try:
        user_profile = UserProfile.objects.get(id=user_profile_id)
        storage = Storage.objects.get(user_profile=user_profile)
        cat = Cat.objects.get(id=cat_id)
        storage_item = StorageItem.objects.get(storage=storage, cat=cat)

        if storage_item.quantity < quantity:
            return JsonResponse({'error': 'Not enough cats in storage.'}, status=400)

        inventory, created = Inventory.objects.get_or_create(user_profile=user_profile)
        inventory_item, created = InventoryItem.objects.get_or_create(inventory=inventory, cat=cat, defaults={'quantity': 0, 'slot': 1})

        # Decrease quantity in storage
        storage_item.quantity -= quantity
        if storage_item.quantity == 0:
            storage_item.delete()
        else:
            storage_item.save()

        # Increase quantity in inventory
        inventory_item.quantity += quantity
        inventory_item.save()

        return JsonResponse({'success': 'Cat moved to inventory successfully.'})

    except UserProfile.DoesNotExist:
        return JsonResponse({'error': 'User profile not found.'}, status=404)
    except Storage.DoesNotExist:
        return JsonResponse({'error': 'Storage not found.'}, status=404)
    except Cat.DoesNotExist:
        return JsonResponse({'error': 'Cat not found.'}, status=404)
    except StorageItem.DoesNotExist:
        return JsonResponse({'error': 'Cat not found in storage.'}, status=404)


@csrf_exempt
@api_view(['POST'])
def add_cat_to_slot(request):
    data = request.data
    user_profile_id = data.get('user_profile_id')
    building_id = data.get('building_id')
    slot_number = data.get('slot_number')
    cat_id = data.get('cat_id')

    try:
        user_profile = UserProfile.objects.get(id=user_profile_id)
        building = Building.objects.get(id=building_id, tile__owner=user_profile)

        # Проверяем наличие кота в инвентаре
        inventory_item = InventoryItem.objects.get(cat_id=cat_id, inventory=user_profile.inventory)
        cat = inventory_item.cat  # Получаем кота из inventory_item

        slot, created = CrossbreederSlot.objects.get_or_create(building=building, slot_number=slot_number)
        if slot.cat:
            return JsonResponse({'error': 'Slot already occupied'}, status=400)

        slot.cat = cat
        slot.save()

        # Уменьшение количества котов в инвентаре
        if inventory_item.quantity > 1:
            inventory_item.quantity -= 1
            inventory_item.save()
        else:
            inventory_item.delete()

        # Проверка на наличие двух котов для скрещивания
        slots = building.crossbreeder_slots.all()
        if slots.count() == 2 and all(slot.cat for slot in slots):
            cat1 = slots[0].cat
            cat2 = slots[1].cat

            # Устанавливаем атрибуты коронованного кота
            cat1.is_crowned = True
            cat1.crowned_at = timezone.now()
            cat1.save()

            # Удаляем котов из слотов
            slots[0].cat = None
            slots[1].cat = None
            slots[0].save()
            slots[1].save()

            # Создаем активный доходный слот
            ActiveIncomeSlot.objects.create(building=building, crowned_cat=cat1)

        return JsonResponse({'success': True, 'slot': slot.id, 'cat': cat.id})
    except UserProfile.DoesNotExist:
        return JsonResponse({'error': 'UserProfile not found'}, status=404)
    except Building.DoesNotExist:
        return JsonResponse({'error': 'Building not found'}, status=404)
    except InventoryItem.DoesNotExist:
        return JsonResponse({'error': 'Cat not found in inventory'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@api_view(['GET'])
def get_building_slots(request, building_id):
    building = get_object_or_404(Building, id=building_id)
    slots = CrossbreederSlot.objects.filter(building=building)

    slots_data = []
    for slot in slots:
        if slot.cat:
            cat_data = {
                'id': slot.cat.id,
                'name': slot.cat.name,
                'income': slot.cat.income,
                'lifespan': slot.cat.life_span,
                'is_crowned': slot.cat.is_crowned,
            }
        else:
            cat_data = None
        slots_data.append({
            'slot_number': slot.slot_number,
            'cat': cat_data
        })

    # Найти слот Active_Income
    active_income_slot = building.active_income_slot if hasattr(building, 'active_income_slot') else None
    if active_income_slot:
        crowned_cat = active_income_slot.crowned_cat
        crowned_cat_data = {
            'id': crowned_cat.id,
            'name': crowned_cat.name,
            'income': crowned_cat.income,
            'lifespan': crowned_cat.life_span,
            'is_crowned': crowned_cat.is_crowned,
        }
    else:
        crowned_cat_data = None

    return JsonResponse({
        'building_id': building.id,
        'slots': slots_data,
        'active_income_slot': crowned_cat_data
    })


@csrf_exempt
@api_view(['POST'])
def remove_cat_from_slot(request):
    data = request.data
    user_profile_id = data.get('user_profile_id')
    building_id = data.get('building_id')
    slot_number = data.get('slot_number')

    try:
        user_profile = UserProfile.objects.get(id=user_profile_id)
        building = Building.objects.get(id=building_id, tile__owner=user_profile)

        slot = CrossbreederSlot.objects.get(building=building, slot_number=slot_number)
        cat = slot.cat

        if not cat:
            return JsonResponse({'error': 'No cat found in this slot'}, status=404)

        # Удаляем кота из слота
        slot.cat = None
        slot.save()

        # Возвращаем кота в инвентарь
        InventoryItem.objects.create(inventory=user_profile.inventory, cat=cat, quantity=1)

        return JsonResponse({'success': True, 'message': 'Cat removed from slot and added to inventory', 'cat_id': cat.id})
    except UserProfile.DoesNotExist:
        return JsonResponse({'error': 'UserProfile not found'}, status=404)
    except Building.DoesNotExist:
        return JsonResponse({'error': 'Building not found'}, status=404)
    except CrossbreederSlot.DoesNotExist:
        return JsonResponse({'error': 'Slot not found'}, status=404)


@api_view(['GET'])
def get_room_slots(request, building_id):
    building = get_object_or_404(Building, id=building_id)
    room = building.room
    slots = RoomSlot.objects.filter(room=room)

    slots_data = []
    for slot in slots:
        slots_data.append({
            'id': slot.id,
            'resources': slot.resources
        })

    return JsonResponse({
        'building_id': building.id,
        'room_slots': slots_data
    })


@api_view(['POST'])
def add_crowned_cat_to_active_income(request):
    data = request.data
    user_profile_id = data.get('user_profile_id')
    building_id = data.get('building_id')
    slot_number = data.get('slot_number')

    try:
        user_profile = UserProfile.objects.get(id=user_profile_id)
        building = Building.objects.get(id=building_id, tile__owner=user_profile)

        # Проверяем наличие коронованного кота в указанном слоте инвентаря
        inventory_item = InventoryItem.objects.filter(
            inventory=user_profile.inventory,
            slot_number=slot_number,
            is_crowned=True
        ).first()

        if not inventory_item:
            return JsonResponse({'error': 'Crowned cat not found in specified slot of inventory'}, status=404)

        cat = inventory_item.cat

        # Проверяем, если уже существует активный слот, удаляем его
        if hasattr(building, 'active_income_slot'):
            existing_active_income_slot = building.active_income_slot
            existing_active_income_slot.delete()

        # Добавляем коронованного кота в активный слот дохода
        ActiveIncomeSlot.objects.create(building=building, crowned_cat=cat, created_at=cat.crowned_at)

        # Удаляем коронованного кота из инвентаря
        inventory_item.delete()

        return JsonResponse(
            {'success': True, 'message': 'Crowned cat added to active income slot'})
    except UserProfile.DoesNotExist:
        return JsonResponse({'error': 'UserProfile not found'}, status=404)
    except Building.DoesNotExist:
        return JsonResponse({'error': 'Building not found'}, status=404)


@api_view(['POST'])
def remove_crowned_cat_from_active_income(request):
    data = request.data
    user_profile_id = data.get('user_profile_id')
    building_id = data.get('building_id')
    slot_number = data.get('slot_number')

    try:
        user_profile = UserProfile.objects.get(id=user_profile_id)
        building = Building.objects.get(id=building_id, tile__owner=user_profile)
        active_income_slot = building.active_income_slot

        if active_income_slot:
            # Проверка, свободен ли указанный слот в инвентаре
            if InventoryItem.objects.filter(inventory=user_profile.inventory, slot_number=slot_number).exists():
                return JsonResponse({'error': 'The specified slot in inventory is already occupied'}, status=400)

            crowned_cat = active_income_slot.crowned_cat
            active_income_slot.delete()

            # Пометить коронованного кота как неактивного
            crowned_cat.is_active = False
            crowned_cat.save()

            # Добавить коронованного кота в указанный слот инвентаря
            InventoryItem.objects.create(inventory=user_profile.inventory, cat=crowned_cat, slot_number=slot_number, is_crowned=True)

            return JsonResponse(
                {'success': True, 'message': 'Crowned cat removed from active income and added to inventory'})
        else:
            return JsonResponse({'error': 'No active income slot found for this building'}, status=404)
    except UserProfile.DoesNotExist:
        return JsonResponse({'error': 'UserProfile not found'}, status=404)
    except Building.DoesNotExist:
        return JsonResponse({'error': 'Building not found'}, status=404)


@api_view(['GET'])
def get_active_income_lifespan(request, building_id):
    building = get_object_or_404(Building, id=building_id)
    active_income_slot = building.active_income_slot

    if active_income_slot:
        current_time = timezone.now()
        time_elapsed = (current_time - active_income_slot.crowned_at).total_seconds()  # используем crowned_at
        lifespan_hours = active_income_slot.crowned_cat.life_span * 3600  # используем life_span
        remaining_lifespan = max(0, lifespan_hours - time_elapsed)

        return JsonResponse({
            'cat_id': active_income_slot.crowned_cat.id,
            'name': active_income_slot.crowned_cat.name,
            'remaining_lifespan_seconds': remaining_lifespan
        })
    else:
        return JsonResponse({'error': 'No active income slot found for this building'}, status=404)


def reduce_crowned_cat_lifespan():
    now = timezone.now()
    active_crowned_cats = CrownedCat.objects.filter(is_active=True)

    for crowned_cat in active_crowned_cats:
        elapsed_time = (now - crowned_cat.created_at).total_seconds()
        remaining_lifespan = crowned_cat.lifespan * 3600 - elapsed_time

        if remaining_lifespan <= 0:
            # Переместить награды в обычный Room
            user_profile = crowned_cat.cat.usercat.user_profile
            # логика перемещения наград в Room

            # Удалить коронованного кота
            crowned_cat.delete()


# Функция для добавления кота в инвентарь (проверяет на корону)
def add_cat_to_inventory(inventory, cat, quantity=1):
    if cat.is_crowned:
        # Коронованные коты не должны стекаться
        InventoryItem.objects.create(inventory=inventory, cat=cat, quantity=quantity, slot=inventory.items.count() + 1)
    else:
        # Логика для обычных котов
        item, created = InventoryItem.objects.get_or_create(inventory=inventory, cat=cat)
        if not created:
            item.quantity += quantity
        item.save()
