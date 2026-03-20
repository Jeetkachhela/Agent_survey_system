"""Flask application factory — production-ready configuration."""
import os
import logging
from logging.handlers import RotatingFileHandler

from flask import Flask, send_from_directory, render_template, request
from flask_login import LoginManager

from config import get_config
from models import db, User

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


def create_app(config_class=None):
    """Create and configure the Flask application.

    Args:
        config_class: Optional config class override for testing.
    """
    app = Flask(__name__)

    # ── Load configuration ────────────────────────────────────
    if config_class is None:
        config_class = get_config()
    app.config.from_object(config_class)

    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    # ── Configure logging ─────────────────────────────────────
    _configure_logging(app)

    # ── Database ──────────────────────────────────────────────
    db.init_app(app)

    # ── Authentication ────────────────────────────────────────
    login_manager = LoginManager()
    login_manager.login_view = 'auth.login'
    login_manager.login_message_category = 'warning'
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    # ── Blueprints ────────────────────────────────────────────
    from routes.auth import auth_bp
    from routes.agent import agent_bp
    from routes.admin import admin_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(agent_bp, url_prefix='/agent')
    app.register_blueprint(admin_bp, url_prefix='/admin')

    # ── Serve uploaded files ──────────────────────────────────
    @app.route('/uploads/<path:filename>')
    def uploaded_file(filename):
        return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

    # ── Security headers (every response) ─────────────────────
    @app.after_request
    def set_security_headers(response):
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'SAMEORIGIN'
        response.headers['X-XSS-Protection'] = '1; mode=block'
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        if not app.debug:
            response.headers['Strict-Transport-Security'] = (
                'max-age=31536000; includeSubDomains'
            )
        return response

    # ── Request logging ───────────────────────────────────────
    @app.after_request
    def log_request(response):
        if not request.path.startswith('/static'):
            app.logger.info(
                '%s %s %s',
                request.method,
                request.full_path.rstrip('?'),
                response.status_code,
            )
        return response

    # ── Error handlers ────────────────────────────────────────
    @app.errorhandler(404)
    def not_found(e):
        return render_template('errors/404.html'), 404

    @app.errorhandler(403)
    def forbidden(e):
        return render_template('errors/403.html'), 403

    @app.errorhandler(500)
    def internal_error(e):
        db.session.rollback()
        app.logger.exception('Internal Server Error: %s', e)
        return render_template('errors/500.html'), 500

    @app.errorhandler(413)
    def file_too_large(e):
        return render_template('errors/413.html'), 413

    # ── Create tables ─────────────────────────────────────────
    with app.app_context():
        db.create_all()

    return app


def _configure_logging(app):
    """Set up file + console logging with rotation."""
    log_dir = os.path.join(BASE_DIR, 'logs')
    os.makedirs(log_dir, exist_ok=True)

    formatter = logging.Formatter(
        '[%(asctime)s] %(levelname)s in %(module)s: %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
    )

    # File handler — rotates at 5 MB, keeps 5 backups
    file_handler = RotatingFileHandler(
        os.path.join(log_dir, 'app.log'),
        maxBytes=5 * 1024 * 1024,
        backupCount=5,
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(getattr(logging, app.config.get('LOG_LEVEL', 'INFO')))

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(logging.INFO)

    app.logger.addHandler(file_handler)
    app.logger.addHandler(console_handler)
    app.logger.setLevel(logging.DEBUG)


# ── Development entry-point ──────────────────────────────────
if __name__ == '__main__':
    app = create_app()
    port = int(os.getenv('PORT', 5000))
    app.run(debug=app.config.get('DEBUG', False), host='127.0.0.1', port=port)
