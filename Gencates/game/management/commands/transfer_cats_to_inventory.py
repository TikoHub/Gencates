from django.core.management.base import BaseCommand
from game.models import UserProfile, Inventory, InventoryItem, Cat, UserCat

class Command(BaseCommand):
    help = 'Transfer existing cats to user inventories'

    def handle(self, *args, **kwargs):
        users = UserProfile.objects.all()
        for user_profile in users:
            inventory, created = Inventory.objects.get_or_create(user_profile=user_profile)
            user_cats = UserCat.objects.filter(user_profile=user_profile)

            for user_cat in user_cats:
                cat = user_cat.cat
                existing_item = InventoryItem.objects.filter(inventory=inventory, cat=cat).first()

                if existing_item:
                    existing_item.quantity += 1
                    existing_item.save()
                else:
                    empty_slot = self.get_empty_slot(inventory)
                    if empty_slot is not None:
                        InventoryItem.objects.create(inventory=inventory, cat=cat, quantity=1, slot=empty_slot)
                    else:
                        self.stdout.write(
                            self.style.WARNING(f"No empty slot available for user: {user_profile.user.username}"))

            # Add initial cats if inventory was newly created
            if created:
                self.add_initial_cats(inventory)

        self.stdout.write(self.style.SUCCESS('Successfully transferred cats to inventories'))

    def get_empty_slot(self, inventory):
        used_slots = InventoryItem.objects.filter(inventory=inventory).values_list('slot', flat=True)
        all_slots = set(range(1, 16))
        available_slots = all_slots - set(used_slots)
        return available_slots.pop() if available_slots else None

    def add_initial_cats(self, inventory):
        initial_items = [
            {'cat': Cat.objects.get(name='Forest Moggy'), 'quantity': 2, 'slot': 1},
            {'cat': Cat.objects.get(name='Desert Moggy'), 'quantity': 2, 'slot': 2},
        ]
        for item_data in initial_items:
            InventoryItem.objects.create(inventory=inventory, **item_data)
