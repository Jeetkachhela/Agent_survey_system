import os
import uuid
from flask import Blueprint, render_template, redirect, url_for, request, flash, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from models import db, Survey, SurveyQuestion, SurveyResponse, SurveyImage
from functools import wraps

agent_bp = Blueprint('agent', __name__)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}


def agent_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if current_user.role != 'agent':
            flash('Access denied.', 'error')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@agent_bp.route('/dashboard')
@login_required
@agent_required
def dashboard():
    page = request.args.get('page', 1, type=int)
    surveys = Survey.query.filter_by(agent_id=current_user.id) \
        .order_by(Survey.submitted_at.desc()) \
        .paginate(page=page, per_page=10, error_out=False)
    return render_template('agent/dashboard.html', surveys=surveys)


@agent_bp.route('/survey/new')
@login_required
@agent_required
def new_survey():
    questions = SurveyQuestion.query.filter_by(is_active=True) \
        .order_by(SurveyQuestion.display_order).all()
    return render_template('agent/survey_form.html', questions=questions)


@agent_bp.route('/survey/submit', methods=['POST'])
@login_required
@agent_required
def submit_survey():
    customer_name = request.form.get('customer_name', '').strip()
    customer_phone = request.form.get('customer_phone', '').strip()
    customer_email = request.form.get('customer_email', '').strip()
    visit_purpose = request.form.get('visit_purpose', '').strip()
    latitude = request.form.get('latitude', type=float)
    longitude = request.form.get('longitude', type=float)
    address = request.form.get('address', '').strip()

    if not customer_name:
        flash('Customer name is required.', 'error')
        return redirect(url_for('agent.new_survey'))

    survey = Survey(
        agent_id=current_user.id,
        customer_name=customer_name,
        customer_phone=customer_phone,
        customer_email=customer_email,
        visit_purpose=visit_purpose,
        latitude=latitude,
        longitude=longitude,
        address=address,
        status='submitted'
    )
    db.session.add(survey)
    db.session.flush()  # Get survey.id

    # Save dynamic question responses
    questions = SurveyQuestion.query.filter_by(is_active=True).all()
    for q in questions:
        answer = request.form.get(f'question_{q.id}', '').strip()
        # Handle checkbox (multiple values)
        if q.question_type == 'checkbox':
            values = request.form.getlist(f'question_{q.id}')
            answer = ', '.join(values)
        if answer:
            response = SurveyResponse(
                survey_id=survey.id,
                question_id=q.id,
                answer_text=answer
            )
            db.session.add(response)

    # Save uploaded images
    files = request.files.getlist('images')
    for f in files:
        if f and f.filename and allowed_file(f.filename):
            ext = f.filename.rsplit('.', 1)[1].lower()
            filename = f"{uuid.uuid4().hex}.{ext}"
            filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
            f.save(filepath)
            image = SurveyImage(
                survey_id=survey.id,
                filename=filename
            )
            db.session.add(image)

    db.session.commit()
    flash('Survey submitted successfully!', 'success')
    return redirect(url_for('agent.dashboard'))


@agent_bp.route('/survey/<int:survey_id>')
@login_required
@agent_required
def view_survey(survey_id):
    survey = Survey.query.filter_by(id=survey_id, agent_id=current_user.id).first_or_404()
    responses = SurveyResponse.query.filter_by(survey_id=survey.id).all()
    images = SurveyImage.query.filter_by(survey_id=survey.id).all()
    return render_template('agent/survey_view.html', survey=survey, responses=responses, images=images)
