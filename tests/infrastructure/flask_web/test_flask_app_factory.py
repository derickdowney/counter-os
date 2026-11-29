from unittest.mock import Mock

from flask import Flask

from counter_os.infrastructure.flask_web.flask_app_factory import create_flask_app
from counter_os.infrastructure.flask_web.flask_routes import bp
from counter_os.infrastructure.persistence.counter_repository_type import (
    CounterRepositoryType,
)


def test_create_flask_web_app_factory_returns_Flask_instance():
    mock_app_config = Mock()
    mock_app_container = Mock()
    assert isinstance(create_flask_app(mock_app_config, mock_app_container), Flask)


def test_create_flask_web_app_factory_stores_ApplicationContainer_arg():
    # Arrange
    mock_app_config = Mock()
    mock_app_config.flask_secret_key = "some secret"
    mock_app_config.counter_repository_type = "some repo"
    mock_app_container = Mock()

    # Act
    flask_app = create_flask_app(mock_app_config, mock_app_container)

    # Assert
    assert flask_app.config["APP_CONTAINER"] == mock_app_container
    assert flask_app.config["SECRET_KEY"] == "some secret"
    assert flask_app.config["COUNTER_REPOSITORY_TYPE"] == "some repo"


def test_create_flask_app_counter_repository_type_MEMORY_translation():
    # Act
    mock_app_config = Mock()
    mock_app_config.counter_repository_type = CounterRepositoryType.MEMORY
    mock_app_container = Mock()

    # Act
    flask_app = create_flask_app(mock_app_config, mock_app_container)

    # Assert
    assert flask_app.config["COUNTER_REPOSITORY_TYPE"] == "In Memory (RAM)"


def test_create_flask_app_counter_repository_type_SQLITE_LOCAL_translation():
    # Act
    mock_app_config = Mock()
    mock_app_config.counter_repository_type = CounterRepositoryType.SQLITE_LOCAL
    mock_app_container = Mock()

    # Act
    flask_app = create_flask_app(mock_app_config, mock_app_container)

    # Assert
    assert flask_app.config["COUNTER_REPOSITORY_TYPE"] == "SQLite"


def test_create_flask_app_counter_repository_type_POSTGRES_LOCAL_translation():
    # Act
    mock_app_config = Mock()
    mock_app_config.counter_repository_type = CounterRepositoryType.POSTGRES_LOCAL
    mock_app_container = Mock()

    # Act
    flask_app = create_flask_app(mock_app_config, mock_app_container)

    # Assert
    assert flask_app.config["COUNTER_REPOSITORY_TYPE"] == "PostgreSQL"


def test_create_flask_web_app_factory_registers_blueprint():
    # Arrange
    mock_app_config = Mock()
    mock_app_container = Mock()

    # Act
    flask_app = create_flask_app(mock_app_config, mock_app_container)

    # Assert
    assert bp.name in flask_app.blueprints
