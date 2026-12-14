from flask import Blueprint, render_template, redirect, url_for, session, flash
from bson.objectid import ObjectId
from app.database import users_collection, history_collection, contests_collection
from app.decorators import admin_required

admin_bp = Blueprint('admin', __name__)

@admin_bp.route('/dashboard')
@admin_required
def dashboard():
    return render_template('admin_dashboard.html')

@admin_bp.route('/manage_users')
@admin_required
def manage_users():
    users = list(users_collection.find({}))
    return render_template('admin_users.html', users=users)

@admin_bp.route('/toggle_role/<user_id>', methods=['POST'])
@admin_required
def toggle_role(user_id):
    user_obj_id = ObjectId(user_id)
    user = users_collection.find_one({'_id': user_obj_id})
    if user:
        new_role = 'user' if user.get('role') == 'admin' else 'admin'
        users_collection.update_one({'_id': user_obj_id}, {'$set': {'role': new_role}})
        flash(f"User '{user['username']}' role changed to '{new_role}'.", 'success')
    return redirect(url_for('admin.manage_users'))

@admin_bp.route('/delete_user/<user_id>', methods=['POST'])
@admin_required
def delete_user(user_id):
    if str(user_id) == session.get('user_id'):
        flash("You cannot delete your own account from the admin panel.", 'danger')
        return redirect(url_for('admin.manage_users'))
    
    user_obj_id = ObjectId(user_id)
    history_collection.delete_many({'user_id': user_obj_id})
    contests_collection.delete_many({'host_id': user_obj_id})
    users_collection.delete_one({'_id': user_obj_id})
    flash('User and all their data has been deleted.', 'success')
    return redirect(url_for('admin.manage_users'))

@admin_bp.route('/all_history')
@admin_required
def all_history():
    pipeline = [
        {'$sort': {'timestamp': -1}},
        {'$lookup': {
            'from': 'users', 'localField': 'user_id', 'foreignField': '_id', 'as': 'user_info'
        }},
        {'$unwind': '$user_info'},
        {'$project': {
            'username': '$user_info.username',
            'type': 1, 'timestamp': 1, 'score': 1, 'total_questions': 1,
            'source_type': 1,
            'mcqs': 1, # Add this line
            'answers': 1 # Add this line
        }}
    ]
    all_history = list(history_collection.aggregate(pipeline))
    return render_template('admin_history.html', history_items=all_history)