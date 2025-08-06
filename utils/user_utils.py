from utils.json_utils import load_json, save_json

def authenticate_user(email, password):
    users = load_json('data/users.json')
    for user in users:
        if user['email'] == email and user['password'] == password:
            return user
    return None

def register_user(user_data):
    users = load_json('data/users.json')
    users.append(user_data)
    save_json('data/users.json', users)

def get_user_by_id(user_id):
    users = load_json('data/users.json')
    for user in users:
        if user['user_id'] == user_id:
            return user
    return None