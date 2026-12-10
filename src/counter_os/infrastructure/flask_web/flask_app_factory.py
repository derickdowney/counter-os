from flask import Flask
from opentelemetry.instrumentation.flask import FlaskInstrumentor

from counter_os.infrastructure.flask_web.flask_settings import FlaskSettings
from counter_os.infrastructure.persistence.counter_repository_type import (
    CounterRepositoryType,
)
from counter_os.interfaces.controllers.counter_controller import CounterController


def create_flask_app(
    settings: FlaskSettings, counter_controller: CounterController
) -> Flask:
    flask_app = Flask(__name__, template_folder="templates")

    flask_app.config["COUNTER_CONTROLLER"] = counter_controller
    flask_app.config["SECRET_KEY"] = settings.secret_key

    counter_repository_type: str
    match settings.counter_repository_type:
        case CounterRepositoryType.MEMORY:
            counter_repository_type = "In Memory (RAM)"
        case CounterRepositoryType.SQLITE_LOCAL:
            counter_repository_type = "SQLite"
        case CounterRepositoryType.POSTGRES_LOCAL:
            counter_repository_type = "PostgreSQL"
        case _:
            counter_repository_type = settings.counter_repository_type
    flask_app.config["COUNTER_REPOSITORY_TYPE"] = counter_repository_type

    from . import flask_routes

    flask_app.register_blueprint(flask_routes.bp)

    # One server span per HTTP request; no-op exporter when telemetry is off.
    FlaskInstrumentor.instrument_app(flask_app, excluded_urls="health")

    return flask_app
