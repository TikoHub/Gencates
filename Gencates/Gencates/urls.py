from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework.routers import DefaultRouter
from game.views import CatViewSet, UserProfileViewSet, IncubatorViewSet, StorageViewSet, CatyCoinViewSet, \
    CrossbreederViewSet, IncomeRoomViewSet, HibernationRoomViewSet, index

router = DefaultRouter()
router.register(r'cats', CatViewSet)
router.register(r'profiles', UserProfileViewSet)
router.register(r'incubators', IncubatorViewSet)
router.register(r'storages', StorageViewSet)
router.register(r'crossbreeders', CrossbreederViewSet)
router.register(r'income_rooms', IncomeRoomViewSet)
router.register(r'hibernation_rooms', HibernationRoomViewSet)
router.register(r'catycoins', CatyCoinViewSet)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include(router.urls)),
    path('api/', include('game.urls')),
    path('', index, name='index'),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
