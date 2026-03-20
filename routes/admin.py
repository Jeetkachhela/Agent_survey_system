import os
import csv
import io
from datetime import datetime, timezone, timedelta
from flask import Blueprint, render_template, redirect, url_for, request, flash, Response, send_file
from flask_login import login_required, current_user
from models import db, User, Survey, SurveyQuestion, SurveyResponse, SurveyImage
from werkzeug.security import generate_password_hash
from functools import wraps
from sqlalchemy.orm import joinedload

admin_bp = Blueprint('admin', __name__)


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if current_user.role != 'admin':
            flash('Access denied.', 'error')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


# ─── Dashboard ───────────────────────────────────────────────
@admin_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    now = datetime.now(timezone.utc)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    total_visits = Survey.query.count()
    today_visits = Survey.query.filter(Survey.submitted_at >= today_start).count()
    total_agents = User.query.filter_by(role='agent').count()
    active_agents = User.query.filter_by(role='agent', is_active_user=True).count()
    converted = Survey.query.filter_by(status='converted').count()
    conversion_rate = round((converted / total_visits * 100), 1) if total_visits > 0 else 0

    # Last 7 days daily counts for chart
    daily_data = []
    for i in range(6, -1, -1):
        day = today_start - timedelta(days=i)
        next_day = day + timedelta(days=1)
        count = Survey.query.filter(Survey.submitted_at >= day, Survey.submitted_at < next_day).count()
        daily_data.append({'date': day.strftime('%b %d'), 'count': count})

    # Agent performance (Optimized aggregation query)
    results = db.session.query(
        User.name,
        db.func.count(Survey.id)
    ).outerjoin(Survey, User.id == Survey.agent_id) \
     .filter(User.role == 'agent') \
     .group_by(User.id).all()

    agent_stats = [{'name': r[0], 'count': r[1]} for r in results]
    agent_stats.sort(key=lambda x: x['count'], reverse=True)

    return render_template('admin/dashboard.html',
                           total_visits=total_visits,
                           today_visits=today_visits,
                           total_agents=total_agents,
                           active_agents=active_agents,
                           conversion_rate=conversion_rate,
                           daily_data=daily_data,
                           agent_stats=agent_stats[:10])


# ─── Manage Agents ──────────────────────────────────────────
@admin_bp.route('/agents')
@login_required
@admin_required
def agents():
    all_agents = User.query.filter_by(role='agent').order_by(User.created_at.desc()).all()
    return render_template('admin/agents.html', agents=all_agents)


@admin_bp.route('/agents/create', methods=['POST'])
@login_required
@admin_required
def create_agent():
    name = request.form.get('name', '').strip()
    email = request.form.get('email', '').strip().lower()
    password = request.form.get('password', '').strip()

    if not all([name, email, password]):
        flash('All fields are required.', 'error')
        return redirect(url_for('admin.agents'))

    if User.query.filter_by(email=email).first():
        flash('Email already exists.', 'error')
        return redirect(url_for('admin.agents'))

    user = User(name=name, email=email, role='agent')
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    flash(f'Agent "{name}" created successfully.', 'success')
    return redirect(url_for('admin.agents'))


@admin_bp.route('/agents/<int:agent_id>/edit', methods=['POST'])
@login_required
@admin_required
def edit_agent(agent_id):
    agent = User.query.get_or_404(agent_id)
    agent.name = request.form.get('name', agent.name).strip()
    new_email = request.form.get('email', agent.email).strip().lower()

    if new_email != agent.email and User.query.filter_by(email=new_email).first():
        flash('Email already in use.', 'error')
        return redirect(url_for('admin.agents'))

    agent.email = new_email
    password = request.form.get('password', '').strip()
    if password:
        agent.set_password(password)

    db.session.commit()
    flash(f'Agent "{agent.name}" updated.', 'success')
    return redirect(url_for('admin.agents'))


@admin_bp.route('/agents/<int:agent_id>/toggle', methods=['POST'])
@login_required
@admin_required
def toggle_agent(agent_id):
    agent = User.query.get_or_404(agent_id)
    agent.is_active_user = not agent.is_active_user
    db.session.commit()
    status = 'activated' if agent.is_active_user else 'deactivated'
    flash(f'Agent "{agent.name}" {status}.', 'success')
    return redirect(url_for('admin.agents'))


# ─── Survey Questions ───────────────────────────────────────
@admin_bp.route('/questions')
@login_required
@admin_required
def questions():
    all_questions = SurveyQuestion.query.order_by(SurveyQuestion.display_order).all()
    return render_template('admin/questions.html', questions=all_questions)


@admin_bp.route('/questions/create', methods=['POST'])
@login_required
@admin_required
def create_question():
    text = request.form.get('question_text', '').strip()
    qtype = request.form.get('question_type', 'text')
    options_raw = request.form.get('options', '').strip()
    is_required = request.form.get('is_required') == 'on'

    if not text:
        flash('Question text is required.', 'error')
        return redirect(url_for('admin.questions'))

    max_order = db.session.query(db.func.max(SurveyQuestion.display_order)).scalar() or 0

    options = [o.strip() for o in options_raw.split(',') if o.strip()] if options_raw else []

    q = SurveyQuestion(
        question_text=text,
        question_type=qtype,
        is_required=is_required,
        display_order=max_order + 1
    )
    q.options = options
    db.session.add(q)
    db.session.commit()
    flash('Question created.', 'success')
    return redirect(url_for('admin.questions'))


@admin_bp.route('/questions/<int:qid>/edit', methods=['POST'])
@login_required
@admin_required
def edit_question(qid):
    q = SurveyQuestion.query.get_or_404(qid)
    q.question_text = request.form.get('question_text', q.question_text).strip()
    q.question_type = request.form.get('question_type', q.question_type)
    options_raw = request.form.get('options', '').strip()
    q.options = [o.strip() for o in options_raw.split(',') if o.strip()] if options_raw else []
    q.is_required = request.form.get('is_required') == 'on'
    db.session.commit()
    flash('Question updated.', 'success')
    return redirect(url_for('admin.questions'))


@admin_bp.route('/questions/<int:qid>/toggle', methods=['POST'])
@login_required
@admin_required
def toggle_question(qid):
    q = SurveyQuestion.query.get_or_404(qid)
    q.is_active = not q.is_active
    db.session.commit()
    flash('Question status toggled.', 'success')
    return redirect(url_for('admin.questions'))


# ─── Submissions ─────────────────────────────────────────────
@admin_bp.route('/submissions')
@login_required
@admin_required
def submissions():
    # Fix N+1 queries by joinedloading the agent relationship
    query = Survey.query.options(joinedload(Survey.agent))

    # Filters
    agent_id = request.args.get('agent_id', type=int)
    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')
    status_filter = request.args.get('status', '')
    location_filter = request.args.get('location', '').strip()

    if agent_id:
        query = query.filter_by(agent_id=agent_id)
    if date_from:
        try:
            df = datetime.strptime(date_from, '%Y-%m-%d').replace(tzinfo=timezone.utc)
            query = query.filter(Survey.submitted_at >= df)
        except ValueError:
            pass
    if date_to:
        try:
            dt = datetime.strptime(date_to, '%Y-%m-%d').replace(tzinfo=timezone.utc) + timedelta(days=1)
            query = query.filter(Survey.submitted_at < dt)
        except ValueError:
            pass
    if status_filter:
        query = query.filter_by(status=status_filter)
    if location_filter:
        query = query.filter(Survey.address.ilike(f'%{location_filter}%'))

    page = request.args.get('page', 1, type=int)
    surveys = query.order_by(Survey.submitted_at.desc()).paginate(page=page, per_page=20, error_out=False)

    agents_list = User.query.filter_by(role='agent').all()
    return render_template('admin/submissions.html',
                           surveys=surveys,
                           agents=agents_list,
                           filters={
                               'agent_id': agent_id or '',
                               'date_from': date_from,
                               'date_to': date_to,
                               'status': status_filter,
                               'location': location_filter
                           })


@admin_bp.route('/submissions/<int:sid>')
@login_required
@admin_required
def view_submission(sid):
    survey = Survey.query.get_or_404(sid)
    responses = SurveyResponse.query.filter_by(survey_id=survey.id).all()
    images = SurveyImage.query.filter_by(survey_id=survey.id).all()
    return render_template('admin/submission_detail.html', survey=survey, responses=responses, images=images)


@admin_bp.route('/submissions/<int:sid>/status', methods=['POST'])
@login_required
@admin_required
def update_status(sid):
    survey = Survey.query.get_or_404(sid)
    new_status = request.form.get('status', survey.status)
    survey.status = new_status
    db.session.commit()
    flash('Status updated.', 'success')
    return redirect(url_for('admin.view_submission', sid=sid))


# ─── Export ──────────────────────────────────────────────────
@admin_bp.route('/export')
@login_required
@admin_required
def export_data():
    fmt = request.args.get('format', 'csv')

    # Fix N+1 queries by joinedloading the agent relationship
    query = Survey.query.options(joinedload(Survey.agent))
    agent_id = request.args.get('agent_id', type=int)
    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')
    location_filter = request.args.get('location', '').strip()

    if agent_id:
        query = query.filter_by(agent_id=agent_id)
    if date_from:
        try:
            df = datetime.strptime(date_from, '%Y-%m-%d').replace(tzinfo=timezone.utc)
            query = query.filter(Survey.submitted_at >= df)
        except ValueError:
            pass
    if date_to:
        try:
            dt = datetime.strptime(date_to, '%Y-%m-%d').replace(tzinfo=timezone.utc) + timedelta(days=1)
            query = query.filter(Survey.submitted_at < dt)
        except ValueError:
            pass
    if location_filter:
        query = query.filter(Survey.address.ilike(f'%{location_filter}%'))

    surveys_list = query.order_by(Survey.submitted_at.desc()).all()

    headers = ['ID', 'Agent', 'Customer Name', 'Phone', 'Email', 'Visit Purpose',
               'Latitude', 'Longitude', 'Address', 'Status', 'Submitted At']

    rows = []
    for s in surveys_list:
        rows.append([
            s.id, s.agent.name, s.customer_name, s.customer_phone or '',
            s.customer_email or '', s.visit_purpose or '',
            s.latitude or '', s.longitude or '', s.address or '',
            s.status, s.submitted_at.strftime('%Y-%m-%d %H:%M') if s.submitted_at else ''
        ])

    if fmt == 'excel':
        from openpyxl import Workbook
        wb = Workbook()
        ws = wb.active
        ws.title = 'Surveys'
        ws.append(headers)
        for row in rows:
            ws.append(row)
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        return send_file(output,
                         mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                         as_attachment=True,
                         download_name='surveys_export.xlsx')
    else:
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(headers)
        writer.writerows(rows)
        return Response(
            output.getvalue(),
            mimetype='text/csv',
            headers={'Content-Disposition': 'attachment; filename=surveys_export.csv'}
        )
