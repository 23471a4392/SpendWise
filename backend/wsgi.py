"""Production WSGI entrypoint for Gunicorn / Waitress."""
from app import create_app

application = create_app()
app = application
