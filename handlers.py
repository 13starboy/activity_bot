import logging
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import ContextTypes, ConversationHandler

from config import *
from models import UserStorage
from services import WeatherService, FoodService, CalculatorService
from utils import create_progress_bar, create_progress_graph, generate_recommendations

logger = logging.getLogger(__name__)

weather_service = WeatherService()
food_service = FoodService()
calculator = CalculatorService()
user_storage = UserStorage()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    user_storage.create_user(user_id)
    
    welcome_text = f"""
Привет, {update.effective_user.first_name}!

Я - Activity Bot, бот для отслеживания физической активности и питания.

Доступные команды:
/set_profile - Настроить профиль
/log_water <мл> - Записать выпитую воду
/log_food <продукт> - Записать прием пищи
/log_workout <тип> <минуты> - Записать тренировку
/check_progress - Показать прогресс
/graph - Показать графики прогресса
/advice - Получить рекомендации
/set_api - Настройка API погоды
/reset_profile - Сбросить профиль
/help - Помощь

Для начала настройте профиль: /set_profile
    """
    
    await update.message.reply_text(welcome_text)
    return ConversationHandler.END

async def reset_profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    
    keyboard = [
        [InlineKeyboardButton("Да, сбросить все данные", callback_data="reset_confirm")],
        [InlineKeyboardButton("Отмена", callback_data="reset_cancel")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        "Вы уверены, что хотите сбросить профиль?\n"
        "Это удалит все ваши данные:\n"
        "- Вес, рост, возраст, активность\n"
        "- Настройки города и температуры\n"
        "- Весь прогресс по воде и калориям\n"
        "- Все записанные тренировки\n\n"
        "Действие нельзя отменить.",
        reply_markup=reply_markup
    )

async def handle_reset_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user_id = str(query.from_user.id)
    
    if query.data == "reset_confirm":
        user_storage.delete_user(user_id)
        user_storage.create_user(user_id)
        await query.edit_message_text("Профиль успешно сброшен. Используйте /set_profile для настройки.")
    else:
        await query.edit_message_text("Сброс профиля отменен.")

async def set_profile_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Давайте настроим ваш профиль. Для начала выберите пол:",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("Мужской", callback_data="gender_male")],
            [InlineKeyboardButton("Женский", callback_data="gender_female")]
        ])
    )
    return GENDER

async def handle_gender(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    if query.data == "gender_male":
        context.user_data['gender'] = "male"
        gender_text = "Мужской"
    else:
        context.user_data['gender'] = "female"
        gender_text = "Женский"
    
    await query.edit_message_text(f"Вы выбрали: {gender_text}")
    await query.message.reply_text("Введите ваш вес в кг:")
    return WEIGHT

async def handle_weight(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        weight = float(update.message.text)
        if weight <= 0 or weight > 300:
            await update.message.reply_text("Пожалуйста, введите корректный вес (1-300 кг):")
            return WEIGHT
        
        context.user_data['weight'] = weight
        await update.message.reply_text("Введите ваш рост в см:")
        return HEIGHT
    except ValueError:
        await update.message.reply_text("Пожалуйста, введите число:")
        return WEIGHT

async def handle_height(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        height = float(update.message.text)
        if height <= 0 or height > 250:
            await update.message.reply_text("Пожалуйста, введите корректный рост (50-250 см):")
            return HEIGHT
        
        context.user_data['height'] = height
        await update.message.reply_text("Введите ваш возраст:")
        return AGE
    except ValueError:
        await update.message.reply_text("Пожалуйста, введите число:")
        return HEIGHT

async def handle_age(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        age = int(update.message.text)
        if age <= 0 or age > 120:
            await update.message.reply_text("Пожалуйста, введите корректный возраст (1-120 лет):")
            return AGE
        
        context.user_data['age'] = age
        await update.message.reply_text("Сколько минут физической активности у вас в день (в среднем)?")
        return ACTIVITY
    except ValueError:
        await update.message.reply_text("Пожалуйста, введите целое число:")
        return AGE

async def handle_activity(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        activity = int(update.message.text)
        if activity < 0 or activity > 1440:
            await update.message.reply_text("Пожалуйста, введите корректное количество минут (0-1440):")
            return ACTIVITY
        
        context.user_data['activity'] = activity
        await update.message.reply_text("В каком городе вы находитесь?")
        return CITY
    except ValueError:
        await update.message.reply_text("Пожалуйста, введите целое число:")
        return ACTIVITY

async def handle_city(update: Update, context: ContextTypes.DEFAULT_TYPE):
    city = update.message.text
    user_id = str(update.effective_user.id)
    
    context.user_data['city'] = city
    
    keyboard = [
        [InlineKeyboardButton("Ввести среднюю температуру", callback_data="temp_manual")],
        [InlineKeyboardButton("Настроить API погоды", callback_data="temp_api")]
    ]
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        f"Город сохранен: {city}\n\n"
        "Для расчета нормы воды нужна температура:\n"
        "- При t > 25°C: +500 мл воды\n"
        "- При t > 30°C: +1000 мл воды\n\n"
        "Выберите способ указания температуры:",
        reply_markup=reply_markup
    )
    
    return TEMPERATURE

async def handle_temperature_choice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    if query.data == "temp_manual":
        await query.edit_message_text("Введите среднюю температуру в вашем регионе в градусах Цельсия:")
        return TEMPERATURE
    else:
        await query.edit_message_text(
            "Введите ваш API ключ от OpenWeatherMap:\n\n"
            "Как получить ключ:\n"
            "1. Зарегистрируйтесь на https://openweathermap.org/api\n"
            "2. Перейдите в 'My API keys'\n"
            "3. Скопируйте ключ\n\n"
            "Или введите 'skip', чтобы пропустить"
        )
        return WEATHER_API

async def handle_temperature_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        temperature = float(update.message.text)
        if temperature < -50 or temperature > 60:
            await update.message.reply_text("Пожалуйста, введите корректную температуру (-50 до 60°C):")
            return TEMPERATURE
        
        context.user_data['temperature'] = temperature
        context.user_data['temperature_source'] = f"Ручной ввод: {temperature}°C"
        context.user_data['api_key'] = ""
        
        return await save_profile(update, context)
    except ValueError:
        await update.message.reply_text("Пожалуйста, введите число:")
        return TEMPERATURE

async def handle_weather_api(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    api_key = update.message.text.strip()
    
    if api_key.lower() == 'skip':
        temperature = 20.0
        context.user_data['temperature'] = temperature
        context.user_data['temperature_source'] = "Используется стандартная температура 20°C"
        context.user_data['api_key'] = ""
    else:
        temperature = weather_service.get_temperature(context.user_data['city'], api_key)
        context.user_data['temperature'] = temperature
        context.user_data['temperature_source'] = f"API погоды: {temperature}°C"
        context.user_data['api_key'] = api_key
    
    return await save_profile(update, context)

async def save_profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    
    user_data = user_storage.get_user(user_id)
    user_data.update({
        'weight': context.user_data['weight'],
        'height': context.user_data['height'],
        'age': context.user_data['age'],
        'activity_minutes': context.user_data['activity'],
        'city': context.user_data['city'],
        'gender': context.user_data['gender'],
        'openweather_api_key': context.user_data.get('api_key', ''),
        'last_update': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })
    
    water_goal = calculator.calculate_water_goal(
        user_data['weight'], user_data['activity_minutes'], context.user_data['temperature']
    )
    
    calorie_goal = calculator.calculate_calorie_goal(
        user_data['weight'], user_data['height'], user_data['age'],
        user_data['activity_minutes'], user_data['gender']
    )
    
    user_data.update({
        'water_goal': water_goal,
        'calorie_goal': calorie_goal
    })
    
    user_storage.save_user(user_data)
    
    result_text = f"""
Профиль успешно сохранен.

Ваши данные:
- Вес: {user_data['weight']} кг
- Рост: {user_data['height']} см
- Возраст: {user_data['age']} лет
- Активность: {user_data['activity_minutes']} мин/день
- Город: {user_data['city']}
- Пол: {'Мужской' if user_data['gender'] == 'male' else 'Женский'}
- {context.user_data['temperature_source']}

Ваши цели на день:
- Норма воды: {water_goal:.0f} мл
- Норма калорий: {calorie_goal:.0f} ккал

Теперь вы можете использовать все функции бота.
    """
    
    await update.message.reply_text(result_text)
    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Настройка профиля отменена.")
    return ConversationHandler.END

async def set_api(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    
    keyboard = [
        [InlineKeyboardButton("Настроить API погоды", callback_data="api_weather")],
        [InlineKeyboardButton("Показать текущие настройки", callback_data="api_show")],
        [InlineKeyboardButton("Отмена", callback_data="api_cancel")]
    ]
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        "Настройка API:\n\n"
        "API погоды (OpenWeatherMap) - для точного учета температуры.\n"
        "Выберите опцию:",
        reply_markup=reply_markup
    )

async def handle_api_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user_id = str(query.from_user.id)
    
    if query.data == "api_weather":
        user_data = user_storage.get_user(user_id)
        city = user_data.get('city', 'ваш город')
        
        await query.edit_message_text(
            f"Введите ваш API ключ от OpenWeatherMap для города {city}:\n\n"
            "Как получить ключ:\n"
            "1. Зарегистрируйтесь на https://openweathermap.org/api\n"
            "2. Перейдите в 'My API keys'\n"
            "3. Скопируйте ключ\n\n"
            "Или введите 'skip', чтобы пропустить"
        )
        return WEATHER_API
    elif query.data == "api_show":
        user_data = user_storage.get_user(user_id)
        
        if user_data.get('openweather_api_key'):
            city = user_data.get('city', 'не указан')
            temperature = weather_service.get_temperature(city, user_data['openweather_api_key'])
            status = f"Настроен для {city}: {temperature}°C"
        else:
            status = "Не настроен"
        
        await query.edit_message_text(
            f"Текущие настройки API:\n\n"
            f"API погоды (OpenWeatherMap): {status}\n\n"
            "Поиск продуктов (OpenFoodFacts): работает автоматически"
        )
    elif query.data == "api_cancel":
        await query.edit_message_text("Настройка API отменена.")

async def log_water(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    user_data = user_storage.get_user(user_id)
    
    if not user_data or user_data['weight'] == 0:
        await update.message.reply_text("Сначала настройте профиль: /set_profile")
        return
    
    if not context.args:
        await update.message.reply_text("Использование: /log_water <количество_в_мл>\nПример: /log_water 500")
        return
    
    try:
        water_amount = float(context.args[0])
        if water_amount <= 0:
            await update.message.reply_text("Пожалуйста, введите положительное число.")
            return
        
        user_data['logged_water'] += water_amount
        user_storage.update_user(user_id, logged_water=user_data['logged_water'])
        
        water_goal = user_data['water_goal']
        logged_water = user_data['logged_water']
        remaining = max(0, water_goal - logged_water)
        
        response = f"""
Вода записана: +{water_amount} мл

Прогресс:
- Выпито: {logged_water:.0f} мл из {water_goal:.0f} мл
- Осталось: {remaining:.0f} мл
- Выполнено: {(logged_water/water_goal*100):.1f}%
        """
        
        if logged_water >= water_goal:
            response += "\nНорма воды выполнена на сегодня!"
        
        await update.message.reply_text(response)
        
    except ValueError:
        await update.message.reply_text("Пожалуйста, введите число.")

async def log_food(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    user_data = user_storage.get_user(user_id)
    
    if not user_data or user_data['weight'] == 0:
        await update.message.reply_text("Сначала настройте профиль: /set_profile")
        return
    
    if not context.args:
        await update.message.reply_text("Использование: /log_food <название_продукта>\nПример: /log_food банан")
        return
    
    food_name = " ".join(context.args)
    
    await update.message.reply_text(f"Ищу '{food_name}' в базе продуктов...")
    
    food_info = food_service.search_food(food_name)
    
    if not food_info:
        await update.message.reply_text(
            f"Продукт '{food_name}' не найден.\n"
            "Введите количество калорий на 100г (число):"
        )
        context.user_data['awaiting_calories'] = True
        context.user_data['food_name'] = food_name
        return
    
    await update.message.reply_text(
        f"Найден продукт: {food_info['name']}\n"
        f"Калорийность: {food_info['calories']} ккал на 100г\n\n"
        "Введите количество в граммах:"
    )
    context.user_data['awaiting_grams'] = True
    context.user_data['food_info'] = food_info

async def handle_manual_calories(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        calories_per_100g = float(update.message.text)
        context.user_data['manual_calories'] = calories_per_100g
        
        await update.message.reply_text(
            f"Калорийность сохранена: {calories_per_100g} ккал/100г\n"
            "Теперь введите количество в граммах:"
        )
        context.user_data['awaiting_grams'] = True
        context.user_data['awaiting_calories'] = False
        
    except ValueError:
        await update.message.reply_text("Пожалуйста, введите число:")

async def handle_food_grams(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        grams = float(update.message.text)
        user_id = str(update.effective_user.id)
        user_data = user_storage.get_user(user_id)
        
        if 'food_info' in context.user_data:
            food_info = context.user_data['food_info']
            calories_per_100g = food_info['calories']
            calories = (calories_per_100g * grams) / 100
            food_name = food_info['name']
        else:
            calories_per_100g = context.user_data['manual_calories']
            calories = (calories_per_100g * grams) / 100
            food_name = context.user_data['food_name']
        
        user_data['logged_calories'] += calories
        user_storage.update_user(user_id, logged_calories=user_data['logged_calories'])
        
        response = f"""
Прием пищи записан:
- Продукт: {food_name}
- Количество: {grams:.0f} г
- Калории: {calories:.1f} ккал

Общее потребление калорий: {user_data['logged_calories']:.0f} ккал
"""
        
        await update.message.reply_text(response)
        
        context.user_data.clear()
        
    except ValueError:
        await update.message.reply_text("Пожалуйста, введите число:")

async def log_workout(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    user_data = user_storage.get_user(user_id)
    
    if not user_data or user_data['weight'] == 0:
        await update.message.reply_text("Сначала настройте профиль: /set_profile")
        return
    
    if len(context.args) < 2:
        await update.message.reply_text(
            "Использование: /log_workout <тип> <минуты>\n"
            "Пример: /log_workout бег 30\n\n"
            "Доступные типы: бег, ходьба, велосипед, плавание, йога, силовая, аэробика, танцы"
        )
        return
    
    workout_type = context.args[0]
    try:
        minutes = int(context.args[1])
        
        if minutes <= 0:
            await update.message.reply_text("Пожалуйста, введите положительное количество минут.")
            return
        
        burned_calories = calculator.calculate_workout_calories(workout_type, minutes, user_data['weight'])
        
        user_data['burned_calories'] += burned_calories
        user_storage.update_user(user_id, burned_calories=user_data['burned_calories'])
        
        extra_water = (minutes // 30) * 200
        
        response = f"""
Тренировка записана:
- Тип: {workout_type}
- Время: {minutes} мин
- Сожжено калорий: {burned_calories:.0f} ккал
- Дополнительная вода: {extra_water} мл

Рекомендация: выпейте дополнительно {extra_water} мл воды
Всего сожжено калорий: {user_data['burned_calories']:.0f} ккал
"""
        
        await update.message.reply_text(response)
        
    except ValueError:
        await update.message.reply_text("Пожалуйста, введите число для минут.")

async def check_progress(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    user_data = user_storage.get_user(user_id)
    
    if not user_data or user_data['weight'] == 0:
        await update.message.reply_text("Сначала настройте профиль: /set_profile")
        return
    
    net_calories = user_data['logged_calories'] - user_data['burned_calories']
    calorie_balance = user_data['calorie_goal'] - net_calories
    
    water_percent = (user_data['logged_water'] / user_data['water_goal'] * 100) if user_data['water_goal'] > 0 else 0
    calorie_percent = (net_calories / user_data['calorie_goal'] * 100) if user_data['calorie_goal'] > 0 else 0
    
    water_bar = create_progress_bar(min(water_percent, 100))
    calorie_bar = create_progress_bar(min(calorie_percent, 100))
    
    response = f"""
ПРОГРЕСС ЗА ДЕНЬ

ВОДА:
- Цель: {user_data['water_goal']:.0f} мл
- Выпито: {user_data['logged_water']:.0f} мл
- Осталось: {max(0, user_data['water_goal'] - user_data['logged_water']):.0f} мл
- {water_bar} {min(water_percent, 100):.1f}%

КАЛОРИИ:
- Цель: {user_data['calorie_goal']:.0f} ккал
- Потреблено: {user_data['logged_calories']:.0f} ккал
- Сожжено: {user_data['burned_calories']:.0f} ккал
- Баланс: {net_calories:.0f} ккал
- {calorie_bar} {min(calorie_percent, 100):.1f}%

РЕЗЮМЕ:
- {"Норма воды выполнена!" if user_data['logged_water'] >= user_data['water_goal'] else "Норма воды не выполнена"}
- {"Норма калорий в пределах цели!" if net_calories <= user_data['calorie_goal'] else f"Превышение на {abs(calorie_balance):.0f} ккал"}
"""
    
    await update.message.reply_text(response)

async def show_graph(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    user_data = user_storage.get_user(user_id)
    
    if not user_data or user_data['weight'] == 0:
        await update.message.reply_text("Сначала настройте профиль: /set_profile")
        return
    
    buf = create_progress_graph(user_data)
    
    buf.seek(0)
    first_bytes = buf.read(4)
    buf.seek(0)
    
    if first_bytes == b'\x89PNG':
        await update.message.reply_photo(
            photo=buf,
            caption="Графики вашего прогресса"
        )
    else:
        graph_text = buf.read().decode('utf-8')
        await update.message.reply_text(f"```{graph_text}```", parse_mode="Markdown")

async def give_advice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    user_data = user_storage.get_user(user_id)
    
    if not user_data or user_data['weight'] == 0:
        await update.message.reply_text("Сначала настройте профиль: /set_profile")
        return
    
    recommendations = generate_recommendations(user_data)
    
    response = "РЕКОМЕНДАЦИИ ДЛЯ ВАС:\n\n" + recommendations
    await update.message.reply_text(response)

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_text = """
ПОМОЩЬ ПО КОМАНДАМ

Профиль:
/set_profile - Настроить профиль
/reset_profile - Сбросить профиль

Логирование:
/log_water <мл> - Записать воду
/log_food <продукт> - Записать еду
/log_workout <тип> <минуты> - Записать тренировку

Отслеживание:
/check_progress - Показать прогресс
/graph - Показать графики
/advice - Получить рекомендации

API:
/set_api - Настройка API погоды

Информация:
/help - Помощь

Примеры:
/log_water 500
/log_food банан
/log_workout бег 30
    """
    await update.message.reply_text(help_text)

async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    logger.error(msg="Exception while handling an update:", exc_info=context.error)
    
    if update and hasattr(update, 'message'):
        await update.message.reply_text(
            "Произошла ошибка. Пожалуйста, попробуйте еще раз или используйте /help"
        )