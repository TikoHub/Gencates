from django.core.management.base import BaseCommand
from game.models import UserProfile, Inventory, InventoryItem, Cat

class Command(BaseCommand):
    help = 'Create inventories for all users'

    def handle(self, *args, **kwargs):
        users = UserProfile.objects.all()
        for user_profile in users:
            inventory, created = Inventory.objects.get_or_create(user_profile=user_profile)
            if created:
                self.add_initial_cats(inventory)

        self.stdout.write(self.style.SUCCESS('Successfully created inventories for all users'))

    def add_initial_cats(self, inventory):
        initial_items = [
            {'cat': Cat.objects.get(name='Forest Moggy'), 'quantity': 2, 'slot': 1},
            {'cat': Cat.objects.get(name='Desert Moggy'), 'quantity': 2, 'slot': 2},
        ]
        for item_data in initial_items:
            InventoryItem.objects.create(inventory=inventory, **item_data)
