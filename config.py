import os
import logging

logger = logging.getLogger(__name__)

def get_bot_token():
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    if token and token.strip():
        logger.info("Токен найден в переменных окружения")
        return token.strip()
    
    token_file = 'token.txt'
    
    if os.path.exists(token_file):
        try:
            with open(token_file, 'r', encoding='utf-8') as f:
                token = f.read().strip()
            
            if token:
                logger.info("Токен найден в token.txt")
                return token
        except Exception as e:
            logger.warning(f"Ошибка чтения token.txt: {e}")
    
    print("\n" + "="*60)
    print("ТОКЕН БОТА НЕ НАЙДЕН")
    print("="*60)
    print("Для работы бота нужен Telegram Bot Token.")
    print("\nКак получить токен:")
    print("1. Откройте Telegram")
    print("2. Найдите @BotFather")
    print("3. Отправьте /newbot")
    print("4. Следуйте инструкциям")
    print("5. Скопируйте полученный токен")
    print("\nПример токена: 1234567890:ABCdefGHIjklMNOpqrsTUVwxyz-123456")
    print("="*60)
    
    token = input("\nВведите ваш Telegram Bot Token: ").strip()
    
    if not token:
        print("Токен не может быть пустым!")
        exit(1)
    
    try:
        with open(token_file, 'w', encoding='utf-8') as f:
            f.write(token)
        print(f"Токен сохранен в {token_file}")
    except Exception as e:
        print(f"Не удалось сохранить токен: {e}")
    
    return token

TELEGRAM_BOT_TOKEN = get_bot_token()

WEIGHT, HEIGHT, AGE, ACTIVITY, CITY, GENDER, TEMPERATURE, WEATHER_API = range(8)

OPENFOODFACTS_URL = "https://world.openfoodfacts.org/cgi/search.pl"
OPENWEATHER_URL = "http://api.openweathermap.org/data/2.5/weather"