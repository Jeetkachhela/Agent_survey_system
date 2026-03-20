"""Production WSGI entry-point.

Usage with Waitress (Windows-compatible):
    waitress-serve --host=0.0.0.0 --port=5000 wsgi:app

Usage with Gunicorn (Linux):
    gunicorn -w 4 -b 0.0.0.0:5000 wsgi:app
"""
import os
from app import create_app
from config import ProductionConfig

app = create_app(ProductionConfig)

if __name__ == '__main__':
    from waitress import serve

    host = os.getenv('HOST', '0.0.0.0')
    port = int(os.getenv('PORT', 5000))
    print(f'🚀 Production server starting on http://{host}:{port}')
    serve(app, host=host, port=port, threads=4)
