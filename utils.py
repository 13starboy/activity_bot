from typing import Dict, Any
import io
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def create_progress_bar(percent: float, width: int = 20):
    filled = int(width * min(percent, 100) / 100)
    empty = width - filled
    return '█' * filled + '░' * empty

def create_progress_graph(user_data: Dict[str, Any]):
    try:
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
        
        water_labels = ['Выпито', 'Осталось']
        water_values = [
            min(user_data['logged_water'], user_data['water_goal']),
            max(0, user_data['water_goal'] - user_data['logged_water'])
        ]
        water_colors = ['#4CAF50', '#FF9800']
        
        ax1.pie(water_values, labels=water_labels, colors=water_colors, autopct='%1.1f%%')
        ax1.set_title('Прогресс по воде')
        
        calorie_labels = ['Потреблено', 'Сожжено', 'Цель']
        calorie_values = [
            user_data['logged_calories'],
            user_data['burned_calories'],
            user_data['calorie_goal']
        ]
        
        ax2.bar(calorie_labels, calorie_values, color=['#FF5722', '#2196F3', '#9C27B0'])
        ax2.set_title('Калории')
        ax2.set_ylabel('Ккал')
        ax2.tick_params(axis='x', rotation=45)
        
        plt.tight_layout()
        
        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=100)
        buf.seek(0)
        plt.close()
        
        return buf
        
    except Exception as e:
        print(f"Ошибка создания графика: {e}")
        
        water_percent = (user_data['logged_water'] / user_data['water_goal'] * 100) if user_data['water_goal'] > 0 else 0
        net_calories = user_data['logged_calories'] - user_data['burned_calories']
        calorie_percent = (net_calories / user_data['calorie_goal'] * 100) if user_data['calorie_goal'] > 0 else 0
        
        graph_text = f"""
ПРОГРЕСС ЗА ДЕНЬ

ВОДА:
{create_progress_bar(water_percent)} {min(water_percent, 100):.1f}%
{user_data['logged_water']:.0f} мл из {user_data['water_goal']:.0f} мл

КАЛОРИИ:
{create_progress_bar(calorie_percent)} {min(calorie_percent, 100):.1f}%
Потреблено: {user_data['logged_calories']:.0f} ккал
Сожжено: {user_data['burned_calories']:.0f} ккал
Баланс: {net_calories:.0f} ккал из {user_data['calorie_goal']:.0f} ккал
"""
        
        buf = io.BytesIO()
        buf.write(graph_text.encode('utf-8'))
        buf.seek(0)
        return buf

def generate_recommendations(user_data: Dict[str, Any]):
    recommendations = []
    
    water_percent = (user_data['logged_water'] / user_data['water_goal'] * 100) if user_data['water_goal'] > 0 else 0
    if water_percent < 50:
        recommendations.append("Пейте больше воды. Попробуйте выпить стакан прямо сейчас.")
    elif water_percent < 80:
        recommendations.append("Хороший прогресс по воде. Еще немного до цели.")
    
    net_calories = user_data['logged_calories'] - user_data['burned_calories']
    if net_calories > user_data['calorie_goal'] * 1.2:
        recommendations.append(
            "Превышение калорий. Низкокалорийные продукты: огурец (15 ккал), сельдерей (16 ккал), помидор (18 ккал)"
        )
    elif net_calories < user_data['calorie_goal'] * 0.8:
        recommendations.append(
            "Недобор калорий. Полезные перекусы: банан (89 ккал), орехи (600 ккал), авокадо (160 ккал)"
        )
    
    if user_data['burned_calories'] < 200:
        recommendations.append("Мало активности. Попробуйте 15-минутную прогулку (сожжет ~80 ккал)")
    
    if not recommendations:
        recommendations.append("Отличная работа! Вы хорошо справляетесь со своими целями.")
    
    return "\n\n".join(recommendations)