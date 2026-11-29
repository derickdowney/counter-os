import os
import subprocess

from counter_os.bootstrap.entrypoints import main


def build():
    subprocess.run(["docker", "compose", "build", "counter-os"], check=True)


def clean():
    subprocess.run(
        ["docker", "compose", "down", "--rmi", "all", "--volumes", "--remove-orphans"],
        check=True,
    )


def cleanstart():
    subprocess.run(["uv", "run", "clean"], check=True)
    subprocess.run(["uv", "run", "build"], check=True)
    subprocess.run(["uv", "run", "start"], check=True)


def dev():
    if os.getenv("COUNTER_REPOSITORY_TYPE", "") == "postgres_local":
        subprocess.run(
            ["docker", "compose", "up", "counter-os-postgres", "-d"], check=True
        )
    main()


def tests():
    subprocess.run(
        [
            "python",
            "-m",
            "pytest",
            "--cov=counter_os",
            "--cov-report=html",
            "--cov-branch",
            "--random-order",
            "-n",
            "auto",
        ],
        check=True,
    )


def start():
    subprocess.run(["docker", "compose", "up", "-d"], check=True)
