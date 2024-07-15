from django.contrib import admin
from django.urls import path, include
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework.routers import DefaultRouter
from django.conf import settings
from django.conf.urls.static import static
from game.views import CatViewSet, UserProfileViewSet, IncubatorViewSet, StorageViewSet, \
    CrossbreederViewSet, IncomeRoomViewSet, HibernationRoomViewSet, create_user_or_login, game_page, \
    check_subscription

router = DefaultRouter()
router.register(r'cats', CatViewSet)
router.register(r'profiles', UserProfileViewSet)
router.register(r'incubators', IncubatorViewSet)
router.register(r'storages', StorageViewSet)
router.register(r'crossbreeders', CrossbreederViewSet)
router.register(r'income_rooms', IncomeRoomViewSet)
router.register(r'hibernation_rooms', HibernationRoomViewSet)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include(router.urls)),
    path('api/', include('game.urls')),
    path('api/check_subscription/', check_subscription, name='check_subscription'),

    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/create_user_or_login/', create_user_or_login, name='create_user_or_login'),
    path('api/game/', game_page, name='game_page'),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
