from dataclasses import dataclass, asdict

@dataclass
class UserProfile:
    user_id: str
    weight: float = 0
    height: float = 0
    age: int = 0
    activity_minutes: int = 0
    city: str = ""
    gender: str = "male"
    water_goal: float = 0
    calorie_goal: float = 0
    logged_water: float = 0
    logged_calories: float = 0
    burned_calories: float = 0
    last_update: str = ""
    openweather_api_key: str = ""
    
    def to_dict(self):
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data):
        return cls(**data)


class UserStorage:
    def __init__(self):
        self.users = {}
    
    def get_user(self, user_id: str):
        return self.users.get(user_id)
    
    def create_user(self, user_id: str):
        if user_id not in self.users:
            self.users[user_id] = {
                'user_id': user_id,
                'weight': 0,
                'height': 0,
                'age': 0,
                'activity_minutes': 0,
                'city': "",
                'gender': "male",
                'water_goal': 0,
                'calorie_goal': 0,
                'logged_water': 0,
                'logged_calories': 0,
                'burned_calories': 0,
                'last_update': "",
                'openweather_api_key': ""
            }
        return self.users[user_id]
    
    def save_user(self, user_data):
        user_id = user_data['user_id']
        self.users[user_id] = user_data
    
    def update_user(self, user_id: str, **kwargs):
        if user_id in self.users:
            self.users[user_id].update(kwargs)
    
    def delete_user(self, user_id: str):
        if user_id in self.users:
            del self.users[user_id]
    
    def get_api_key(self, user_id: str):
        user = self.get_user(user_id)
        return user.get('openweather_api_key', '') if user else ''
    
    def set_api_key(self, user_id: str, api_key: str):
        self.update_user(user_id, openweather_api_key=api_key)