from unittest.mock import Mock

from flask import Flask
from flask.testing import FlaskClient
from werkzeug.test import TestResponse

import counter_os.infrastructure.flask_web.flask_routes
from counter_os.bootstrap.application_container import ApplicationContainer
from counter_os.infrastructure.flask_web.flask_app_factory import create_flask_app
from counter_os.infrastructure.flask_web.flask_routes import bp
from counter_os.interfaces.operation_result import OperationSuccess
from counter_os.interfaces.view_models.counter_view_model import CounterViewModel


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


def test_route_index_success(monkeypatch):
    # Arrange
    mock_counter_vm = CounterViewModel(37)
    mock_op_success = OperationSuccess(mock_counter_vm)
    mock_app_container: ApplicationContainer = Mock()
    mock_app_container.counter_controller.handle_get.return_value = mock_op_success
    mock_app_config = Mock()
    mock_app_config.counter_repository_type = "some repo type"
    flask_app: Flask = create_flask_app(mock_app_config, mock_app_container)
    client: FlaskClient = flask_app.test_client()
    mock_render_template = Mock(return_value="fake html")
    monkeypatch.setattr(
        counter_os.infrastructure.flask_web.flask_routes,
        "render_template",
        mock_render_template,
    )

    # Act
    response: TestResponse = client.get("/")

    # Assert
    assert response.status_code == 200
    assert response.content_type == "text/html; charset=utf-8"
    assert response.get_data(as_text=True) == "fake html"
    mock_render_template.assert_called_once_with(
        "index.html", current_count=37, repo_type="some repo type"
    )


# NEED TO IMPLEMENT TESTS FOR EVERYTHING BESIDES HOME PAGE! RAN OUT OF TIME!
