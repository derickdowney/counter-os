from dataclasses import dataclass


@dataclass(frozen=True)
class FlaskSettings:
    """Settings the Flask frontend needs, built by the composition root."""

    app_env: str
    port: int
    secret_key: str
    counter_repository_type: str
