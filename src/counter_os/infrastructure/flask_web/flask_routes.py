from flask import Blueprint

bp = Blueprint("counter", __name__)


@bp.get("/health")
def health_check():
    return {"status": "healthy"}


@bp.get("/")
def display_home_page():
    return "Hello world!"
