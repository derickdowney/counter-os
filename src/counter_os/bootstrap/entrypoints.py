import argparse
import sys

from counter_os.bootstrap.application_configuration import ApplicationConfiguration
from counter_os.bootstrap.application_container_factory import (
    create_application_container,
)
from counter_os.infrastructure.click_cli.click_cli_app import ClickCliApp
from counter_os.infrastructure.flask_web.flask_settings import FlaskSettings
from counter_os.infrastructure.flask_web.flask_web_app import FlaskWebApp
from counter_os.infrastructure.telemetry.telemetry import (
    TelemetrySettings,
    configure_telemetry,
)
from counter_os.interfaces.presenters.click_counter_presenter import (
    ClickCounterPresenter,
)
from counter_os.interfaces.presenters.flask_counter_presenter import (
    FlaskCounterPresenter,
)


def main():
    try:
        parser = argparse.ArgumentParser()
        parser.add_argument("-f", required=False, help="Frontend")
        parser.add_argument("-r", required=False, help="Counter Repository Type")
        args = parser.parse_args()

        app_config = ApplicationConfiguration.from_environment(
            counter_repository_type_override=args.r,
            frontend_override=args.f,
        )
        configure_telemetry(
            TelemetrySettings(
                app_env=app_config.app_env,
                frontend_type=app_config.frontend_type,
                counter_repository_type=app_config.counter_repository_type,
            )
        )
        app_container = create_application_container(app_config)

        if isinstance(app_container.counter_presenter, ClickCounterPresenter):
            click_cli_app = ClickCliApp(
                app_container.counter_controller,
                app_container.counter_repository,
            )
            return click_cli_app.run()
        if isinstance(app_container.counter_presenter, FlaskCounterPresenter):
            if app_config.flask_secret_key == "":
                print(".env file must set FLASK_SECRET_KEY", file=sys.stderr)
                return 1
            flask_settings = FlaskSettings(
                app_env=app_config.app_env,
                port=app_config.flask_port,
                secret_key=app_config.flask_secret_key,
                counter_repository_type=app_config.counter_repository_type,
            )
            flask_web_app = FlaskWebApp(
                flask_settings, app_container.counter_controller
            )
            return flask_web_app.run()
    except KeyboardInterrupt:
        print("\nGoodbye!")
        return 0
    except Exception as e:
        print(f"Error: {str(e)}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    main()
