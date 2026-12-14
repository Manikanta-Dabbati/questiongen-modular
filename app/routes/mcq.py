import io
import datetime
import os
from flask import (Blueprint, render_template, request, redirect, url_for, 
                   session, flash, send_file)
from PyPDF2 import PdfReader
from bson.objectid import ObjectId
from xhtml2pdf import pisa
from app.database import history_collection
from app.decorators import login_required
# We only need to import the OpenAI service now
from app.services.ollama_service import generate_mcqs_from_ollama

mcq_bp = Blueprint('mcq', __name__)

@mcq_bp.route('/generate_mcqs', methods=['POST'])
@login_required
def generate_mcqs():
    source_type = 'topic' if 'topic' in request.form and request.form.get('topic') else 'text'
    content_to_send = ""

    if source_type == 'topic':
        content_to_send = request.form.get('topic', '').strip()
    else: # Handle text/file input
        content_to_send += request.form.get('text_input', '').strip()
        for file in request.files.getlist('files[]'):
            if file and file.filename != '':
                try:
                    if file.filename.lower().endswith('.pdf'):
                        reader = PdfReader(file)
                        for page in reader.pages:
                            content_to_send += page.extract_text() + "\n"
                    elif file.filename.lower().endswith('.txt'):
                        content_to_send += file.read().decode('utf-8') + "\n"
                except Exception as e:
                    flash(f"Error reading file {file.filename}: {e}", 'danger')
                    return redirect(url_for('core.dashboard'))

    if not content_to_send.strip():
        flash('Please provide text, a file, or a topic to generate MCQs.', 'warning')
        return redirect(url_for('core.dashboard'))

    try:
        num_mcqs = int(request.form.get('num_questions', '5'))
    except ValueError:
        num_mcqs = 5

    # --- THIS LINE IS NOW CORRECTED ---
    # Call the OpenAI service function
    generated_mcqs = generate_mcqs_from_ollama(content_to_send, source_type, num_mcqs)

    if not generated_mcqs:
        flash('Could not generate MCQs. The AI service may be busy or the input was invalid.', 'danger')
        return redirect(url_for('core.dashboard'))

    history_entry = {
        'user_id': ObjectId(session['user_id']),
        'type': 'mcqs_generated_by_ai',
        'source_type': source_type,
        'source_content': content_to_send[:500],
        'num_mcqs_requested': num_mcqs,
        'mcqs': generated_mcqs,
        'timestamp': datetime.datetime.now(datetime.timezone.utc)
    }
    result = history_collection.insert_one(history_entry)
    history_id = str(result.inserted_id)
    
    flash('MCQs generated successfully!', 'success')
    return redirect(url_for('mcq.display_mcqs', history_id=history_id))

@mcq_bp.route('/display_mcqs/<history_id>')
@login_required
def display_mcqs(history_id):
    mcq_set = history_collection.find_one({'_id': ObjectId(history_id)})
    if not mcq_set:
        flash('MCQ set not found.', 'danger')
        return redirect(url_for('core.dashboard'))
    session['generated_mcqs'] = mcq_set['mcqs'] # Store in session for quiz
    session['last_generated_quiz_set_id'] = history_id
    return render_template('mcqs.html', mcqs=mcq_set.get('mcqs', []), history_id=history_id)

@mcq_bp.route('/start_quiz')
@login_required
def start_quiz():
    mcqs = session.get('generated_mcqs')
    if not mcqs:
        flash('No MCQs available to start a quiz. Please generate some first.', 'warning')
        return redirect(url_for('core.dashboard'))

    session['current_quiz_mcqs'] = mcqs
    session['current_question_index'] = 0
    session['quiz_score'] = 0
    session['quiz_answers'] = []
    
    return redirect(url_for('mcq.quiz_page'))

@mcq_bp.route('/quiz_page', methods=['GET', 'POST'])
@login_required
def quiz_page():
    if 'current_quiz_mcqs' not in session:
        return redirect(url_for('core.dashboard'))

    mcqs = session['current_quiz_mcqs']
    index = session.get('current_question_index', 0)

    if index >= len(mcqs):
        return redirect(url_for('mcq.quiz_results'))

    if request.method == 'POST':
        user_answer = request.form.get('user_answer')
        correct_answer = mcqs[index]['answer']
        if user_answer == correct_answer:
            session['quiz_score'] = session.get('quiz_score', 0) + 1
        
        session['quiz_answers'].append({
            'question': mcqs[index]['question'], 'options': mcqs[index]['options'],
            'user_answer': user_answer, 'correct_answer': correct_answer,
            'is_correct': (user_answer == correct_answer)
        })
        session['current_question_index'] = index + 1
        return redirect(url_for('mcq.quiz_page'))

    return render_template('quiz.html', question=mcqs[index], question_number=index + 1, total_questions=len(mcqs))

@mcq_bp.route('/quiz_results')
@login_required
def quiz_results():
    if 'current_quiz_mcqs' not in session:
        return redirect(url_for('core.dashboard'))
    
    quiz_score = session.get('quiz_score', 0)
    total_questions = len(session.get('current_quiz_mcqs', []))
    quiz_answers = session.get('quiz_answers', [])
    
    history_entry = {
        'user_id': ObjectId(session['user_id']),
        'type': 'quiz_result',
        'score': quiz_score,
        'total_questions': total_questions,
        'answers': quiz_answers,
        'timestamp': datetime.datetime.now(datetime.timezone.utc),
        'source_generation_id': ObjectId(session.get('last_generated_quiz_set_id'))
    }
    history_collection.insert_one(history_entry)

    # Clean up session
    session.pop('current_quiz_mcqs', None)
    session.pop('generated_mcqs', None)
    session.pop('current_question_index', None)
    session.pop('quiz_score', None)
    session.pop('quiz_answers', None)
    session.pop('last_generated_quiz_set_id', None)

    return render_template('quiz_results.html', score=quiz_score, total_questions=total_questions, quiz_details=quiz_answers)

@mcq_bp.route('/generate_pdf/<mcq_id>/<include_answers>')
@login_required
def generate_pdf(mcq_id, include_answers):
    try:
        mcqs_data = history_collection.find_one({'_id': ObjectId(mcq_id)})
        display_answers = include_answers.lower() == 'true'
        rendered_html = render_template('pdf_template.html', mcqs=mcqs_data['mcqs'], include_answers=display_answers)
        
        pdf_output = io.BytesIO()
        pisa.CreatePDF(rendered_html, dest=pdf_output)
        pdf_output.seek(0)
        
        filename = f"mcqs_{mcq_id}{'_with_answers' if display_answers else ''}.pdf"
        return send_file(pdf_output, mimetype='application/pdf', as_attachment=True, download_name=filename)
    except Exception as e:
        flash(f'An error occurred during PDF generation: {e}', 'danger')
        return redirect(url_for('mcq.display_mcqs', history_id=mcq_id))