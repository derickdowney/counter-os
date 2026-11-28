from flask import Blueprint, render_template

bp = Blueprint("counter", __name__)


@bp.get("/health")
def health_check():
    return {"status": "healthy"}


@bp.get("/")
def display_home_page():
    return render_template("index.html", current_count=14)
