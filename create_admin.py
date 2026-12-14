import os
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash
from app import create_app
import app.database as database

load_dotenv()

app = create_app(os.getenv('FLASK_CONFIG', 'development'))

with app.app_context():
    username = input("Enter admin username: ")
    password = input("Enter admin password: ")

    if database.users_collection.find_one({'username': username}):
        print("Username already exists. Please choose a different one.")
    else:
        hashed_password = generate_password_hash(password)

        database.users_collection.insert_one({'username': username, 'password': hashed_password, 'role': 'admin'})

        print(f"Admin user '{username}' created successfully!")