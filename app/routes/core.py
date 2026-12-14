from flask import Blueprint, render_template, redirect, url_for, session
from app.database import history_collection, users_collection
from app.decorators import login_required
from bson.objectid import ObjectId

core_bp = Blueprint('core', __name__)

@core_bp.route('/')
def home():
    if 'user_id' in session:
        return redirect(url_for('core.dashboard'))
    return render_template('home.html')

@core_bp.route('/dashboard')
@login_required
def dashboard():
    return render_template('index.html')

@core_bp.route('/leaderboard')
@login_required
def leaderboard():
    pipeline = [
        {'$match': {'type': 'quiz_result'}},
        {'$group': {
            '_id': '$user_id',
            'average_score': {'$avg': '$score'},
            'total_quizzes': {'$sum': 1}
        }},
        {'$sort': {'average_score': -1, 'total_quizzes': -1}},
        {'$lookup': {
            'from': 'users', 'localField': '_id', 'foreignField': '_id', 'as': 'user_info'
        }},
        {'$unwind': '$user_info'},
        {'$project': {
            '_id': 0, 'username': '$user_info.username', 'average_score': {'$round': ['$average_score', 2]}, 'total_quizzes': 1
        }}
    ]
    leaderboard_data = list(history_collection.aggregate(pipeline))
    return render_template('leaderboard.html', leaderboard_data=leaderboard_data)

@core_bp.route('/privacy_policy')
def privacy_policy():
    return render_template('privacy_policy.html')

@core_bp.route('/terms_of_service')
def terms_of_service():
    return render_template('terms_of_service.html')