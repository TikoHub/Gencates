from django.core.management.base import BaseCommand
from game.models import Tile, UserProfile

class Command(BaseCommand):
    help = 'Update initial tile positions for all users'

    def handle(self, *args, **kwargs):
        self.update_initial_tile_positions()

    def update_initial_tile_positions(self):
        users = UserProfile.objects.all()
        for user in users:
            tiles = Tile.objects.filter(owner=user)
            if tiles.count() > 0:
                tiles[0].position = 1
            if tiles.count() > 1:
                tiles[1].position = 2
            if tiles.count() > 2:
                tiles[2].position = 3
            if tiles.count() > 3:
                tiles[3].position = 4
            for tile in tiles:
                tile.save()
        self.stdout.write(self.style.SUCCESS('Successfully updated tile positions'))
