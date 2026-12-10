import sys
from typing import Any

from flask import Flask
from gunicorn.app.base import BaseApplication as gunicorn_base

from counter_os.infrastructure.application_environment_type import (
    ApplicationEnvironmentType,
)
from counter_os.infrastructure.flask_web.flask_app_factory import create_flask_app
from counter_os.infrastructure.flask_web.flask_settings import FlaskSettings
from counter_os.interfaces.controllers.counter_controller import CounterController


class FlaskWebApp:
    settings: FlaskSettings
    flask_app: Flask

    def __init__(self, settings: FlaskSettings, counter_controller: CounterController):
        self.settings = settings
        self.flask_app = create_flask_app(settings, counter_controller)

    def run(self) -> int:
        match self.settings.app_env:
            case ApplicationEnvironmentType.DEVELOPMENT:
                self.flask_app.run(
                    host="127.0.0.1",
                    port=self.settings.port,
                    debug=True,
                )
                return 0
            case ApplicationEnvironmentType.PRODUCTION:
                gunicorn_run(self.settings, self.flask_app)
                return 0
            case _:
                print(
                    f'"{self.settings.app_env}" is not a valid APP_ENV',
                    file=sys.stderr,
                )
                print(
                    'Starting app with "development" application environment type',
                    file=sys.stderr,
                )
                self.flask_app.run(
                    host="127.0.0.1",
                    port=self.settings.port,
                    debug=True,
                )
                return 0


def gunicorn_run(settings: FlaskSettings, flask_app: Flask):
    options: dict[str, object] = {
        "bind": f"0.0.0.0:{settings.port}",
        "workers": 1,
    }
    StandaloneGunicornApplication(flask_app, options).run()


class StandaloneGunicornApplication(gunicorn_base):
    def __init__(self, app: Flask, options: dict[str, object]):
        self.application = app
        self.options = options
        super().__init__()

    def load_config(self) -> None:
        assert self.cfg is not None
        for key, value in self.options.items():
            if key in self.cfg.settings and value is not None:
                self.cfg.set(key.lower(), value)

    def load(self) -> Any:
        return self.application
