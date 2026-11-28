from flask import Blueprint, current_app, render_template

from counter_os.bootstrap.application_container import ApplicationContainer
from counter_os.interfaces.operation_result import OperationResult, OperationSuccess
from counter_os.interfaces.view_models.counter_view_model import CounterViewModel

bp = Blueprint("counter", __name__)


@bp.get("/health")
def health_check():
    return {"status": "healthy"}


@bp.get("/")
def display_home_page():
    app: ApplicationContainer = current_app.config["APP_CONTAINER"]
    op_result: OperationResult = app.counter_controller.handle_get()

    if isinstance(op_result, OperationSuccess):
        counter_vm: CounterViewModel = op_result.success_vm
        return render_template("index.html", current_count=counter_vm.current_count)
    return "something"
