from unittest.mock import Mock

import pytest
from flask import Flask

from counter_os.infrastructure.application_environment_type import (
    ApplicationEnvironmentType,
)
from counter_os.infrastructure.flask_web.flask_settings import FlaskSettings
from counter_os.infrastructure.flask_web.flask_web_app import (
    FlaskWebApp,
    StandaloneGunicornApplication,
    gunicorn_run,
)


def test_FlaskWebApp_cannot_init_without_args():
    with pytest.raises(TypeError):
        FlaskWebApp()


def test_FlaskWebApp_init_requires_settings_and_controller():
    # Arrange
    mock_settings = Mock()
    mock_controller = Mock()

    # Act
    flask_web_app = FlaskWebApp(mock_settings, mock_controller)

    # Assert
    assert flask_web_app.settings == mock_settings
    assert flask_web_app.flask_app.config["COUNTER_CONTROLLER"] == mock_controller


def test_FlaskWebApp_init_creates_flask_app():
    # Arrange
    mock_settings = Mock()
    mock_controller = Mock()

    # Act
    flask_web_app = FlaskWebApp(mock_settings, mock_controller)

    # Assert
    assert isinstance(flask_web_app.flask_app, Flask)


def test_FlaskWebApp_run_when_app_env_invalid(monkeypatch, capsys):
    # Arrange
    mock_settings = Mock()
    mock_settings.app_env = "test"
    mock_settings.port = 43210
    mock_controller = Mock()
    mock_flask_app = Mock()
    monkeypatch.setattr(
        "counter_os.infrastructure.flask_web.flask_web_app.create_flask_app",
        lambda *args, **kwargs: mock_flask_app,
    )
    flask_web_app = FlaskWebApp(mock_settings, mock_controller)

    # Act
    exitcode: int = flask_web_app.run()

    # Assert
    output = capsys.readouterr()
    assert output.out == ""
    assert (
        output.err
        == '"test" is not a valid APP_ENV\nStarting app with "development" application environment type\n'
    )
    mock_flask_app.run.assert_called_once_with(debug=True, host="127.0.0.1", port=43210)
    assert exitcode == 0


def test_FlaskWebApp_run_when_app_env_development(monkeypatch):
    # Arrange
    mock_settings = Mock()
    mock_settings.app_env = ApplicationEnvironmentType.DEVELOPMENT
    mock_settings.port = 4321
    mock_controller = Mock()
    mock_flask_app = Mock()
    monkeypatch.setattr(
        "counter_os.infrastructure.flask_web.flask_web_app.create_flask_app",
        lambda *args, **kwargs: mock_flask_app,
    )
    flask_web_app = FlaskWebApp(mock_settings, mock_controller)

    # Act
    exitcode: int = flask_web_app.run()

    # Assert
    mock_flask_app.run.assert_called_once_with(debug=True, host="127.0.0.1", port=4321)
    assert exitcode == 0


def test_FlaskWebApp_run_when_app_env_production(monkeypatch):
    # Arrange
    mock_settings = Mock()
    mock_settings.app_env = ApplicationEnvironmentType.PRODUCTION
    mock_controller = Mock()
    flask_web_app = FlaskWebApp(mock_settings, mock_controller)
    mock_gunicorn_run = Mock()
    monkeypatch.setattr(
        "counter_os.infrastructure.flask_web.flask_web_app.gunicorn_run",
        mock_gunicorn_run,
    )

    # Act
    exitcode: int = flask_web_app.run()

    # Assert
    mock_gunicorn_run.assert_called_once_with(mock_settings, flask_web_app.flask_app)
    assert exitcode == 0


def test_gunicorn_run(monkeypatch):
    # Arrange
    mock_settings: FlaskSettings = Mock()
    mock_settings.port = 111
    mock_flask_app: Flask = Mock()
    mock_gunicorn_app_instance: StandaloneGunicornApplication = Mock()
    mock_standalone_gunicorn_app = Mock(return_value=mock_gunicorn_app_instance)
    monkeypatch.setattr(
        "counter_os.infrastructure.flask_web.flask_web_app.StandaloneGunicornApplication",
        mock_standalone_gunicorn_app,
    )

    # Act
    gunicorn_run(mock_settings, mock_flask_app)

    # Assert
    mock_standalone_gunicorn_app.assert_called_once_with(
        mock_flask_app, {"bind": "0.0.0.0:111", "workers": 1}
    )
    mock_gunicorn_app_instance.run.assert_called_once_with()
