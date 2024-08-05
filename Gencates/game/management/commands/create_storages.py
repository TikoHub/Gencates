from django.core.management.base import BaseCommand
from game.models import Storage, UserProfile

class Command(BaseCommand):
    help = 'Create storage for all users'

    def handle(self, *args, **options):
        for user_profile in UserProfile.objects.all():
            if not Storage.objects.filter(user_profile=user_profile).exists():
                Storage.objects.create(user_profile=user_profile)
                self.stdout.write(self.style.SUCCESS(f'Storage created for user {user_profile.user.username}'))
