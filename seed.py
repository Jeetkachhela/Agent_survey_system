"""Seed the database with default admin, sample agents, and survey questions."""
from app import create_app
from models import db, User, SurveyQuestion, Survey, SurveyResponse
from datetime import datetime, timezone, timedelta
import random

app = create_app()

with app.app_context():
    # Skip if data already exists
    if User.query.first():
        print('Database already seeded. Skipping.')
    else:
        # ── Admin ──
        admin = User(name='Admin', email='admin@survey.com', role='admin')
        admin.set_password('admin123')
        db.session.add(admin)

        # ── Sample Agents ──
        agent1 = User(name='Rahul Sharma', email='rahul@survey.com', role='agent')
        agent1.set_password('agent123')
        db.session.add(agent1)

        agent2 = User(name='Priya Patel', email='priya@survey.com', role='agent')
        agent2.set_password('agent123')
        db.session.add(agent2)

        db.session.flush()

        # ── Survey Questions ──
        questions_data = [
            ('How did the customer hear about us?', 'select', ['Social Media', 'Referral', 'Advertisement', 'Walk-in', 'Other'], True),
            ('Rate customer interest level (1-5)', 'radio', ['1', '2', '3', '4', '5'], True),
            ('What products/services was the customer interested in?', 'checkbox', ['Product A', 'Product B', 'Product C', 'Service X', 'Service Y'], False),
            ('Customer feedback or comments', 'textarea', [], False),
            ('Follow-up required?', 'radio', ['Yes', 'No'], True),
        ]

        q_objects = []
        for i, (text, qtype, options, required) in enumerate(questions_data):
            q = SurveyQuestion(
                question_text=text,
                question_type=qtype,
                is_required=required,
                display_order=i + 1
            )
            q.options = options
            db.session.add(q)
            q_objects.append(q)

        db.session.flush()

        # ── Sample Surveys ──
        now = datetime.now(timezone.utc)
        sample_customers = ['Amit Kumar', 'Sneha Gupta', 'Vikram Singh', 'Meera Nair',
                            'Arjun Reddy', 'Kavita Joshi', 'Ravi Verma', 'Anita Das',
                            'Mohit Kapoor', 'Nisha Rao', 'Sanjay Mishra', 'Pooja Bhatt']
        purposes = ['Product Demo', 'Sales Follow-up', 'New Lead', 'Customer Support', 'Renewal']
        statuses = ['submitted', 'reviewed', 'converted']

        for idx, name in enumerate(sample_customers):
            agent = agent1 if idx % 2 == 0 else agent2
            s = Survey(
                agent_id=agent.id,
                customer_name=name,
                customer_phone=f'+91-98765{random.randint(10000, 99999)}',
                customer_email=f'{name.split()[0].lower()}@example.com',
                visit_purpose=random.choice(purposes),
                latitude=28.6139 + random.uniform(-0.05, 0.05),
                longitude=77.2090 + random.uniform(-0.05, 0.05),
                address='New Delhi, India',
                status=random.choice(statuses),
                submitted_at=now - timedelta(days=random.randint(0, 13), hours=random.randint(0, 12))
            )
            db.session.add(s)
            db.session.flush()

            # Random answers
            for q in q_objects:
                if q.question_type == 'select' and q.options:
                    ans = random.choice(q.options)
                elif q.question_type == 'radio' and q.options:
                    ans = random.choice(q.options)
                elif q.question_type == 'checkbox' and q.options:
                    ans = ', '.join(random.sample(q.options, k=random.randint(1, min(3, len(q.options)))))
                elif q.question_type == 'textarea':
                    ans = random.choice(['Great experience', 'Needs follow-up', 'Very interested', 'Will decide later', ''])
                else:
                    ans = 'Sample answer'
                if ans:
                    db.session.add(SurveyResponse(survey_id=s.id, question_id=q.id, answer_text=ans))

        db.session.commit()
        print('Database seeded successfully!')
        print('  Admin:  admin@survey.com / admin123')
        print('  Agent1: rahul@survey.com / agent123')
        print('  Agent2: priya@survey.com / agent123')
