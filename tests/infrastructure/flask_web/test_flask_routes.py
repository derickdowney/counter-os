from unittest.mock import Mock

from flask import Flask
from flask.testing import FlaskClient
from werkzeug.test import TestResponse

from counter_os.bootstrap.application_container import ApplicationContainer
from counter_os.infrastructure.flask_web.flask_app_factory import create_flask_app
from counter_os.infrastructure.flask_web.flask_routes import bp


def test_route_health_check():
    # Arrange (without create_flask_app() factory dependency)
    flask_app = Flask(__name__)
    flask_app.register_blueprint(bp)
    client: FlaskClient = flask_app.test_client()

    # Act
    response: TestResponse = client.get("/health")

    # Assert
    assert response.status_code == 200
    assert response.get_data(as_text=True) == '{"status":"healthy"}\n'
    assert response.json == {"status": "healthy"}
    assert response.content_type == "application/json"


def test_route_index():
    # Arrange
    mock_app_container: ApplicationContainer = Mock()
    flask_app: Flask = create_flask_app(mock_app_container)
    client: FlaskClient = flask_app.test_client()

    # Act
    response: TestResponse = client.get("/")

    # Assert
    assert response.status_code == 200
    assert response.content_type == "text/html; charset=utf-8"
