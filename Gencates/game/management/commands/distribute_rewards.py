'''from .models import UserProfile


def distribute_rewards():
    levels = [
        (1, {"coins": 1000, "reward": "Desert Moggy"}),
        (2, {"coins": 2500, "reward": "Siamese"}),
        (5, {"coins": 5000, "reward": "Maine Coon"}),
        (10, {"coins": 10000, "reward": "Ragdoll", "extra": "Amethyst"}),
        (25, {"coins": 25000, "reward": "Peterbald", "extra": "5 amethysts"}),
        (50, {"coins": 50000, "reward": "Serengeti", "extra": "20 amethysts"}),
        (100, {"coins": 100000, "reward": "British Shorthair", "extra": "50 amethysts"}),
        (500, {"coins": 500000, "reward": "Bengal", "extra": "100 amethysts", "extra2": "Lawn tile"}),
        (2500, {"coins": 2500000, "reward": "Sphynx", "extra": "250 amethysts", "extra2": "Cat's house"}),
        (10000, {"coins": 10000000, "reward": "Khao Manee", "extra": "Lawn tile", "extra2": "Cat's house", "extra3": "500 amethysts"})
    ]

    for user_profile in UserProfile.objects.all():
        invited_friends_count = UserProfile.objects.filter(referred_by=user_profile).count()
        for level, rewards in levels:
            if invited_friends_count >= level and user_profile.level < level:
                user_profile.coins += rewards["coins"]
                user_profile.level = level
                user_profile.add_reward(rewards["reward"])
                if "extra" in rewards:
                    user_profile.add_reward(rewards["extra"])
                if "extra2" in rewards:
                    user_profile.add_reward(rewards["extra2"])
                if "extra3" in rewards:
                    user_profile.add_reward(rewards["extra3"])
                user_profile.save()

# Вызовите эту функцию при запуске продукта
distribute_rewards()
'''