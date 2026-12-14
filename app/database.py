from pymongo import MongoClient

db = None
users_collection = None
history_collection = None
contests_collection = None

def init_db(app):
    global db, users_collection, history_collection, contests_collection
    mongo_uri = app.config['MONGO_URI']
    client = MongoClient(mongo_uri)
    db = client.get_default_database()
    
    users_collection = db['users']
    history_collection = db['history']
    contests_collection = db['contests']