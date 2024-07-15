from django.contrib import admin
from .models import Cat, UserProfile, Incubator, Storage, Crossbreeder, IncomeRoom, HibernationRoom, TelegramUser

class CatAdmin(admin.ModelAdmin):
    list_display = ('name', 'income', 'life_span')
    search_fields = ('name',)

class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'level', 'CatyCoins', 'telegram_user', 'tg_uid', 'level', 'amethysts', 'rocks', 'woods', 'referrals_count')
    search_fields = ('user__username', 'telegram_user__user_id', 'tg_uid', 'referral_code')

class IncubatorAdmin(admin.ModelAdmin):
    list_display = ('user', 'last_spawn_time')

class StorageAdmin(admin.ModelAdmin):
    list_display = ('user', 'coins')

class CrossbreederAdmin(admin.ModelAdmin):
    list_display = ('user',)

class IncomeRoomAdmin(admin.ModelAdmin):
    list_display = ('user', 'name', 'is_active')

class HibernationRoomAdmin(admin.ModelAdmin):
    list_display = ('user', 'name', 'is_active')

class TelegramUserAdmin(admin.ModelAdmin):
    list_display = ('user_id', 'username', 'first_name', 'last_name', 'created_at')
    search_fields = ('user_id', 'username')

# Register models
admin.site.register(Cat, CatAdmin)
admin.site.register(UserProfile, UserProfileAdmin)
admin.site.register(Incubator, IncubatorAdmin)
admin.site.register(Storage, StorageAdmin)
admin.site.register(Crossbreeder, CrossbreederAdmin)
admin.site.register(IncomeRoom, IncomeRoomAdmin)
admin.site.register(HibernationRoom, HibernationRoomAdmin)
admin.site.register(TelegramUser, TelegramUserAdmin)
