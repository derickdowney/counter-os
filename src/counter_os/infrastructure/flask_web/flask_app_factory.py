from flask import Flask

from counter_os.bootstrap.application_configuration import ApplicationConfiguration
from counter_os.bootstrap.application_container import ApplicationContainer


def create_flask_app(
    app_config: ApplicationConfiguration, app_container: ApplicationContainer
) -> Flask:
    flask_app = Flask(__name__, template_folder="templates")

    flask_app.config["APP_CONTAINER"] = app_container
    flask_app.config["SECRET_KEY"] = app_config.flask_secret_key
    flask_app.config["COUNTER_REPOSITORY_TYPE"] = app_config.counter_repository_type

    from . import flask_routes

    flask_app.register_blueprint(flask_routes.bp)

    return flask_app
