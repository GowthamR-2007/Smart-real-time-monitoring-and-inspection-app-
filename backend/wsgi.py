"""Production WSGI entrypoint."""

from app import create_app, start_background_services

app = create_app("production")
start_background_services(app)
