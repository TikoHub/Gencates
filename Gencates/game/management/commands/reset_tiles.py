from django.core.management.base import BaseCommand
from game.models import UserProfile, Tile
from game.views import create_initial_tiles


class Command(BaseCommand):
    help = 'Reset tiles for all users'

    def handle(self, *args, **kwargs):
        users = UserProfile.objects.all()
        for user_profile in users:
            # Удаляем существующие тайлы
            Tile.objects.filter(owner=user_profile).delete()
            # Создаем новые тайлы
            create_initial_tiles(user_profile)
        self.stdout.write(self.style.SUCCESS('Successfully reset tiles for all users'))
