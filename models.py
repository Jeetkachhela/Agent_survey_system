"""SQLAlchemy models — optimised for PostgreSQL.

Tables:
    users              — Admin / Agent accounts
    survey_questions   — Configurable dynamic questions
    surveys            — Visit survey submissions
    survey_responses   — Answers to dynamic questions
    survey_images      — Uploaded image references
"""
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timezone
import json

db = SQLAlchemy()


# ═══════════════════════════════════════════════════════════
#  Users
# ═══════════════════════════════════════════════════════════
class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.Text, nullable=False)
    role = db.Column(db.String(20), nullable=False, default='agent', index=True)
    is_active_user = db.Column(db.Boolean, default=True, nullable=False, server_default='true')
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=db.text("(now() at time zone 'utc')"),
    )

    # Relationships
    surveys = db.relationship('Survey', backref='agent', lazy='dynamic',
                              cascade='all, delete-orphan')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def is_active(self):
        return self.is_active_user

    def __repr__(self):
        return f'<User {self.id} {self.email} ({self.role})>'


# ═══════════════════════════════════════════════════════════
#  Survey Questions (admin-configurable)
# ═══════════════════════════════════════════════════════════
class SurveyQuestion(db.Model):
    __tablename__ = 'survey_questions'

    id = db.Column(db.Integer, primary_key=True)
    question_text = db.Column(db.Text, nullable=False)
    question_type = db.Column(
        db.String(50), nullable=False, default='text',
    )  # text | select | radio | checkbox | textarea
    options_json = db.Column(db.Text, default='[]')
    is_required = db.Column(db.Boolean, default=False, nullable=False, server_default='false')
    display_order = db.Column(db.Integer, default=0, nullable=False, server_default='0')
    is_active = db.Column(db.Boolean, default=True, nullable=False, server_default='true')
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=db.text("(now() at time zone 'utc')"),
    )

    @property
    def options(self):
        try:
            return json.loads(self.options_json) if self.options_json else []
        except (json.JSONDecodeError, TypeError):
            return []

    @options.setter
    def options(self, value):
        self.options_json = json.dumps(value) if value else '[]'

    def __repr__(self):
        return f'<SurveyQuestion {self.id} "{self.question_text[:40]}">'


# ═══════════════════════════════════════════════════════════
#  Surveys (visit submissions)
# ═══════════════════════════════════════════════════════════
class Survey(db.Model):
    __tablename__ = 'surveys'
    __table_args__ = (
        db.Index('ix_surveys_agent_submitted', 'agent_id', 'submitted_at'),
        db.Index('ix_surveys_status', 'status'),
    )

    id = db.Column(db.Integer, primary_key=True)
    agent_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )

    # Customer details
    customer_name = db.Column(db.String(250), nullable=False)
    customer_phone = db.Column(db.String(50))
    customer_email = db.Column(db.String(250))
    visit_purpose = db.Column(db.String(500))

    # Location
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    address = db.Column(db.Text)

    # Status workflow: submitted → reviewed → converted
    status = db.Column(db.String(50), default='submitted', nullable=False, server_default='submitted')

    submitted_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=db.text("(now() at time zone 'utc')"),
        index=True,
    )

    # Relationships
    responses = db.relationship(
        'SurveyResponse', backref='survey', lazy='dynamic',
        cascade='all, delete-orphan', passive_deletes=True,
    )
    images = db.relationship(
        'SurveyImage', backref='survey', lazy='dynamic',
        cascade='all, delete-orphan', passive_deletes=True,
    )

    def __repr__(self):
        return f'<Survey {self.id} by agent={self.agent_id} [{self.status}]>'


# ═══════════════════════════════════════════════════════════
#  Survey Responses (answers to dynamic questions)
# ═══════════════════════════════════════════════════════════
class SurveyResponse(db.Model):
    __tablename__ = 'survey_responses'
    __table_args__ = (
        db.Index('ix_surveyresponses_survey_question', 'survey_id', 'question_id'),
    )

    id = db.Column(db.Integer, primary_key=True)
    survey_id = db.Column(
        db.Integer,
        db.ForeignKey('surveys.id', ondelete='CASCADE'),
        nullable=False,
    )
    question_id = db.Column(
        db.Integer,
        db.ForeignKey('survey_questions.id', ondelete='SET NULL'),
        nullable=True,
    )
    answer_text = db.Column(db.Text)

    question = db.relationship('SurveyQuestion')

    def __repr__(self):
        return f'<SurveyResponse survey={self.survey_id} q={self.question_id}>'


# ═══════════════════════════════════════════════════════════
#  Survey Images
# ═══════════════════════════════════════════════════════════
class SurveyImage(db.Model):
    __tablename__ = 'survey_images'

    id = db.Column(db.Integer, primary_key=True)
    survey_id = db.Column(
        db.Integer,
        db.ForeignKey('surveys.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    filename = db.Column(db.String(300), nullable=False)
    uploaded_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=db.text("(now() at time zone 'utc')"),
    )

    def __repr__(self):
        return f'<SurveyImage {self.id} survey={self.survey_id}>'
