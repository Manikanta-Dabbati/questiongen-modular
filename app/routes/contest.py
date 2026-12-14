import datetime
import secrets
from flask import (Blueprint, render_template, request, redirect, url_for, 
                   session, flash)
from werkzeug.security import generate_password_hash, check_password_hash
from bson.objectid import ObjectId
from app.database import history_collection, contests_collection
from app.decorators import login_required

contest_bp = Blueprint('contest', __name__)

@contest_bp.route('/create_contest', methods=['GET', 'POST'])
@login_required
def create_contest():
    user_obj_id = ObjectId(session['user_id'])

    if request.method == 'POST':
        contest_name = request.form.get('contest_name')
        quiz_set_id = request.form.get('quiz_set_id')

        if not contest_name or not quiz_set_id:
            flash('Contest Name and a selected Quiz Set are required.', 'danger')
            return redirect(url_for('contest.create_contest'))

        quiz_set = history_collection.find_one({'_id': ObjectId(quiz_set_id), 'user_id': user_obj_id})
        if not quiz_set or 'mcqs' not in quiz_set:
            flash('Invalid Quiz Set selected.', 'danger')
            return redirect(url_for('contest.create_contest'))

        hashed_password = None
        if request.form.get('privacy_setting') == 'private' and request.form.get('password'):
            hashed_password = generate_password_hash(request.form.get('password'))

        contest_doc = {
            'contest_name': contest_name,
            'description': request.form.get('description', ''),
            'quiz_set_id': ObjectId(quiz_set_id),
            'num_questions': len(quiz_set['mcqs']),
            'unique_link_id': secrets.token_urlsafe(16),
            'host_id': user_obj_id,
            'host_username': session['username'],
            'created_at': datetime.datetime.now(datetime.timezone.utc),
            'status': 'active',
            'privacy_setting': request.form.get('privacy_setting', 'public'),
            'password': hashed_password,
            'participants': []
        }
        contests_collection.insert_one(contest_doc)
        flash('Contest created successfully!', 'success')
        return redirect(url_for('contest.contest_list'))

    # For GET request
    user_mcq_sets = list(history_collection.find({
        'user_id': user_obj_id,
        'type': 'mcqs_generated_by_ai'
    }).sort('timestamp', -1))
    
    return render_template('create_contest.html', user_mcq_sets=user_mcq_sets)


@contest_bp.route('/contest_list')
@login_required
def contest_list():
    user_obj_id = ObjectId(session['user_id'])
    my_contests = list(contests_collection.find({'host_id': user_obj_id}).sort('created_at', -1))
    public_contests = list(contests_collection.find({'privacy_setting': 'public', 'host_id': {'$ne': user_obj_id}}).sort('created_at', -1))
    
    return render_template('contest_list.html', my_contests=my_contests, public_contests=public_contests)


@contest_bp.route('/join_contest/<unique_link_id>', methods=['GET', 'POST'])
@login_required
def join_contest(unique_link_id):
    contest = contests_collection.find_one({'unique_link_id': unique_link_id})
    if not contest:
        flash('Contest not found.', 'danger')
        return redirect(url_for('contest.contest_list'))

    if contest['privacy_setting'] == 'private' and str(contest['host_id']) != session['user_id']:
        if 'contest_access_granted' not in session or session['contest_access_granted'] != str(contest['_id']):
            if request.method == 'POST':
                password = request.form.get('password')
                if contest.get('password') and check_password_hash(contest['password'], password):
                    session['contest_access_granted'] = str(contest['_id']) # Grant access
                else:
                    flash('Incorrect password.', 'danger')
                    return redirect(url_for('contest.join_contest', unique_link_id=unique_link_id))
            else:
                return render_template('join_contest.html', contest=contest, requires_password=True)

    quiz_set = history_collection.find_one({'_id': contest['quiz_set_id']})
    if not quiz_set or 'mcqs' not in quiz_set:
        flash('Contest questions could not be loaded.', 'danger')
        return redirect(url_for('contest.contest_list'))
    
    session['current_contest_mcqs'] = quiz_set['mcqs']
    session['current_contest_id'] = str(contest['_id'])
    session['contest_question_index'] = 0
    session['contest_score'] = 0
    session['contest_answers'] = []
    
    return redirect(url_for('contest.contest_quiz_page'))


@contest_bp.route('/contest_quiz_page', methods=['GET', 'POST'])
@login_required
def contest_quiz_page():
    if 'current_contest_mcqs' not in session:
        return redirect(url_for('core.dashboard'))

    mcqs = session['current_contest_mcqs']
    index = session.get('contest_question_index', 0)

    if index >= len(mcqs):
        return redirect(url_for('contest.contest_quiz_results'))

    if request.method == 'POST':
        user_answer = request.form.get('user_answer')
        correct_answer = mcqs[index]['answer']
        if user_answer == correct_answer:
            session['contest_score'] = session.get('contest_score', 0) + 1
        
        session['contest_answers'].append({
            'question': mcqs[index]['question'], 'options': mcqs[index]['options'],
            'user_answer': user_answer, 'correct_answer': correct_answer,
            'is_correct': (user_answer == correct_answer)
        })
        session['contest_question_index'] = index + 1
        return redirect(url_for('contest.contest_quiz_page'))
    
    return render_template('contest_quiz.html', question=mcqs[index], question_number=index + 1, total_questions=len(mcqs))


@contest_bp.route('/contest_quiz_results')
@login_required
def contest_quiz_results():
    if 'current_contest_id' not in session:
        return redirect(url_for('core.dashboard'))

    user_id = session['user_id']
    contest_id = session['current_contest_id']
    score = session.get('contest_score', 0)

    # Add user's score to the participants list in the contest document
    contests_collection.update_one(
        {'_id': ObjectId(contest_id)},
        {'$push': {
            'participants': {
                'user_id': ObjectId(user_id),
                'username': session['username'],
                'score': score
            }
        }}
    )
    
    results_data = {
        'score': score,
        'total_questions': len(session.get('current_contest_mcqs', [])),
        'contest_answers': session.get('contest_answers', []),
        'contest_id': contest_id
    }

    # Clean up session
    session.pop('current_contest_mcqs', None)
    session.pop('current_contest_id', None)
    session.pop('contest_question_index', None)
    session.pop('contest_score', None)
    session.pop('contest_answers', None)
    session.pop('contest_access_granted', None)

    return render_template('contest_quiz_results.html', **results_data)


@contest_bp.route('/contest_leaderboard/<contest_id>')
@login_required
def contest_leaderboard(contest_id):
    contest = contests_collection.find_one({'_id': ObjectId(contest_id)})
    if not contest:
        flash('Contest not found.', 'danger')
        return redirect(url_for('contest.contest_list'))
    
    # Sort participants by score in descending order
    leaderboard = sorted(contest.get('participants', []), key=lambda p: p['score'], reverse=True)

    return render_template('contest_leaderboard.html', contest=contest, leaderboard_data=leaderboard)


@contest_bp.route('/delete_contest/<contest_id>', methods=['POST'])
@login_required
def delete_contest(contest_id):
    contest = contests_collection.find_one({'_id': ObjectId(contest_id)})
    if contest and str(contest['host_id']) == session['user_id']:
        contests_collection.delete_one({'_id': ObjectId(contest_id)})
        flash('Contest deleted successfully.', 'success')
    else:
        flash('You are not authorized to delete this contest.', 'danger')
    return redirect(url_for('contest.contest_list'))