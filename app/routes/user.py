from flask import Blueprint, render_template, session, redirect, url_for, flash
from bson.objectid import ObjectId
from app.database import users_collection, history_collection
from app.decorators import login_required
import datetime

user_bp = Blueprint('user', __name__)

@user_bp.route('/dashboard')
@login_required
def dashboard():
    user_id = session.get('user_id')
    user = users_collection.find_one({'_id': ObjectId(user_id)})
    
    # Retrieve recent history for the dashboard
    history_pipeline = [
        {'$match': {'user_id': ObjectId(user_id)}},
        {'$sort': {'timestamp': -1}},
        {'$limit': 5},
        {'$project': {
            'type': 1, 'timestamp': 1, 'score': 1, 'total_questions': 1,
            'source_type': 1,
            'mcqs': 1, # Make sure MCQs are included
            'answers': 1 # Make sure answers are included
        }}
    ]
    recent_history = list(history_collection.aggregate(history_pipeline))
    
    # Retrieve user stats for the dashboard
    user_stats = users_collection.find_one({'_id': ObjectId(user_id)}, {'_id': 0, 'username': 1, 'quiz_stats': 1, 'generation_stats': 1})
    
    return render_template('user_dashboard.html', user=user, recent_history=recent_history, user_stats=user_stats)

@user_bp.route('/history')
@login_required
def history():
    user_id = session.get('user_id')
    
    # Aggregation pipeline to get user's complete history with renamed fields
    # and explicit inclusion of mcqs and answers for the details view
    pipeline = [
        {'$match': {'user_id': ObjectId(user_id)}},
        {'$sort': {'timestamp': -1}},
        {'$project': {
            '_id': 1,
            'type': 1,
            'timestamp': 1,
            'score': 1,
            'total_questions': 1,
            'answers_details': '$answers',
            'mcqs': 1, # Make sure mcqs are included for generation history
            'source': '$source_type',
            'num_questions': '$num_mcqs_requested'
        }}
    ]
    user_history = list(history_collection.aggregate(pipeline))
    
    return render_template('history.html', history_items=user_history)

@user_bp.route('/profile')
@login_required
def profile():
    user_id = session.get('user_id')
    user = users_collection.find_one({'_id': ObjectId(user_id)})
    return render_template('profile.html', user=user)

@user_bp.route('/update_profile', methods=['POST'])
@login_required
def update_profile():
    # Placeholder for update profile logic
    flash("Profile update functionality is not yet implemented.", "info")
    return redirect(url_for('user.profile'))

@user_bp.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('is_admin', None)
    flash("You have been logged out successfully.", "success")
    return redirect(url_for('main.index'))