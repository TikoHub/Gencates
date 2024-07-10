# utils.py

def generate_referral_link(user_profile):
    bot_username = 'GeneCatsBot'
    referral_code = user_profile.telegram_user.user_id
    telegram_link = f'https://t.me/{bot_username}?start={referral_code}'
    return telegram_link
