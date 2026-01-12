import requests
import logging
from typing import Optional, Dict
from config import OPENWEATHER_URL, OPENFOODFACTS_URL

logger = logging.getLogger(__name__)


class WeatherService:
    @staticmethod
    def get_temperature(city: str, api_key: str = None):
        if not api_key:
            logger.info("API ключ погоды не указан, используем 20°C")
            return 20.0
        
        try:
            params = {
                'q': city,
                'appid': api_key,
                'units': 'metric',
                'lang': 'ru'
            }
            
            response = requests.get(OPENWEATHER_URL, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            temp = data['main']['temp']
            city_name = data.get('name', city)
            
            logger.info(f"Получена температура для {city_name}: {temp}°C")
            return temp
            
        except Exception as e:
            logger.error(f"Ошибка API погоды: {e}")
            return 20.0


class FoodService:
    @staticmethod
    def search_food(food_name: str):
        try:
            params = {
                'search_terms': food_name,
                'search_simple': 1,
                'action': 'process',
                'json': 1,
                'page_size': 5
            }
            
            logger.info(f"Поиск продукта: {food_name}")
            response = requests.get(OPENFOODFACTS_URL, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            products = data.get('products', [])
            
            if not products:
                logger.info(f"Продукт '{food_name}' не найден в OpenFoodFacts")
                return None
            
            for product in products:
                product_name = product.get('product_name', '')
                calories = product.get('nutriments', {}).get('energy-kcal_100g')
                
                if not product_name or calories is None:
                    continue
                
                return {
                    'name': product_name,
                    'calories': float(calories),
                    'brand': product.get('brands', ''),
                    'serving_size': product.get('serving_size', '100g'),
                    'barcode': product.get('code', '')
                }
            
            logger.info(f"У продукта '{food_name}' нет данных о калорийности")
            return None
            
        except Exception as e:
            logger.error(f"Ошибка API OpenFoodFacts: {e}")
            return None


class CalculatorService:
    @staticmethod
    def calculate_water_goal(weight: float, activity_minutes: int, temperature: float):
        base = weight * 30
        
        activity_bonus = (activity_minutes // 30) * 500
        
        temp_bonus = 0
        if temperature > 25:
            temp_bonus = 500
        if temperature > 30:
            temp_bonus = 1000
        
        total = base + activity_bonus + temp_bonus
        logger.info(f"Расчет воды: вес={weight}кг, активность={activity_minutes}мин, t={temperature}°C, норма={total}мл")
        return round(total)
    
    @staticmethod
    def calculate_calorie_goal(weight: float, height: float, age: int, 
                               activity_minutes: int, gender: str = "male"):
        if gender == "male":
            bmr = 10 * weight + 6.25 * height - 5 * age + 5
        else:
            bmr = 10 * weight + 6.25 * height - 5 * age - 161
        
        if activity_minutes >= 60:
            activity_factor = 1.725
        elif activity_minutes >= 30:
            activity_factor = 1.55
        elif activity_minutes >= 15:
            activity_factor = 1.375
        else:
            activity_factor = 1.2
        
        total = bmr * activity_factor
        logger.info(f"Расчет калорий: вес={weight}кг, рост={height}см, возраст={age}лет, активность={activity_minutes}мин, пол={gender}, норма={total}ккал")
        return round(total)
    
    @staticmethod
    def calculate_workout_calories(workout_type: str, minutes: int, weight: float):
        met_values = {
            'бег': 8.0,
            'ходьба': 3.5,
            'велосипед': 7.0,
            'плавание': 6.0,
            'йога': 3.0,
            'силовая': 6.0,
            'аэробика': 7.5,
            'танцы': 5.0,
            'футбол': 7.0,
            'баскетбол': 8.0
        }
        
        met = met_values.get(workout_type.lower(), 5.0)
        calories = (met * weight * minutes) / 60
        
        logger.info(f"Расчет тренировки: тип={workout_type}, время={minutes}мин, вес={weight}кг, калории={calories}")
        return round(calories)