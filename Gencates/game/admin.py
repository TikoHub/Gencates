from django.contrib import admin
from .models import Cat, UserProfile, Incubator, Crossbreeder, IncomeRoom, HibernationRoom, TelegramUser, \
        Inventory, InventoryItem, Storage, StorageItem, Tile, Building, CrownedCat, ActiveIncomeSlot, CrossbreederSlot
# Register your models here.


class CatAdmin(admin.ModelAdmin):
    list_display = ('name', 'income', 'life_span')
    search_fields = ('name',)


class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'level', 'CatyCoins', 'telegram_user', 'tg_uid', 'level', 'amethysts', 'rocks', 'woods', 'referrals_count')
    search_fields = ('user__username', 'telegram_user__user_id', 'tg_uid', 'referral_code')


class IncubatorAdmin(admin.ModelAdmin):
    list_display = ('user', 'last_spawn_time')


class StorageItemInline(admin.TabularInline):
    model = StorageItem
    extra = 0  # Убирает пустые дополнительные строки


@admin.register(Storage)
class StorageAdmin(admin.ModelAdmin):
    list_display = ('user_profile',)
    inlines = [StorageItemInline]


@admin.register(StorageItem)
class StorageItemAdmin(admin.ModelAdmin):
    list_display = ('storage', 'cat', 'quantity', 'slot')
    list_filter = ('storage', 'cat')


class CrossbreederAdmin(admin.ModelAdmin):
    list_display = ('user',)


class IncomeRoomAdmin(admin.ModelAdmin):
    list_display = ('user', 'name', 'is_active')


class HibernationRoomAdmin(admin.ModelAdmin):
    list_display = ('user', 'name', 'is_active')


class TelegramUserAdmin(admin.ModelAdmin):
    list_display = ('user_id', 'username', 'first_name', 'last_name', 'created_at')
    search_fields = ('user_id', 'username')


class InventoryItemInline(admin.TabularInline):
    model = InventoryItem
    extra = 1


class InventoryAdmin(admin.ModelAdmin):
    inlines = [InventoryItemInline]
    list_display = ('user_profile', 'get_items')

    def get_items(self, obj):
        return [item.cat.name for item in obj.items.all()]
    get_items.short_description = 'Items'


class InventoryItemAdmin(admin.ModelAdmin):
    list_display = ('inventory', 'cat', 'quantity', 'slot')
    list_filter = ('inventory', 'cat')
    search_fields = ('inventory__user_profile__user__username', 'cat__name')


@admin.register(Tile)
class TileAdmin(admin.ModelAdmin):
    list_display = ('id', 'type', 'position', 'status', 'owner')
    list_filter = ('type', 'status')
    search_fields = ('owner__user__username',)

# Регистрация модели Building
@admin.register(Building)
class BuildingAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'production_speed', 'tile')
    list_filter = ('name',)
    search_fields = ('tile__owner__user__username',)

# Регистрация модели CrossbreederSlot
@admin.register(CrossbreederSlot)
class CrossbreederSlotAdmin(admin.ModelAdmin):
    list_display = ('id', 'building', 'slot_number', 'cat')
    list_filter = ('building', 'slot_number')
    search_fields = ('building__tile__owner__user__username',)

# Регистрация модели CrownedCat
@admin.register(CrownedCat)
class CrownedCatAdmin(admin.ModelAdmin):
    list_display = ('id', 'cat', 'lifespan')
    search_fields = ('cat__name',)

# Регистрация модели ActiveIncomeSlot
@admin.register(ActiveIncomeSlot)
class ActiveIncomeSlotAdmin(admin.ModelAdmin):
    list_display = ('id', 'building', 'crowned_cat')
    search_fields = ('building__tile__owner__user__username',)


admin.site.register(Cat, CatAdmin)
admin.site.register(UserProfile, UserProfileAdmin)
admin.site.register(Incubator, IncubatorAdmin)
admin.site.register(Crossbreeder, CrossbreederAdmin)
admin.site.register(IncomeRoom, IncomeRoomAdmin)
admin.site.register(HibernationRoom, HibernationRoomAdmin)
admin.site.register(TelegramUser, TelegramUserAdmin)
admin.site.register(Inventory, InventoryAdmin)
admin.site.register(InventoryItem)

