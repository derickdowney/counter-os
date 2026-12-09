from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from counter_os.bootstrap.application_container import ApplicationContainer
from counter_os.interfaces.operation_result import (
    OperationError,
    OperationResult,
    OperationSuccess,
)
from counter_os.interfaces.view_models.counter_view_model import CounterViewModel
from counter_os.interfaces.view_models.error_view_model import ErrorViewModel

bp = Blueprint("counter", __name__)


@bp.get("/health")
def health_check():
    return {"status": "healthy"}


@bp.get("/")
def display_home_page():
    app: ApplicationContainer = current_app.config["APP_CONTAINER"]
    op_result: OperationResult = app.counter_controller.handle_get()

    if isinstance(op_result, OperationSuccess) and isinstance(
        op_result.success_vm, CounterViewModel
    ):
        counter_vm: CounterViewModel = op_result.success_vm
        return render_template(
            "index.html",
            current_count=counter_vm.current_count,
            repo_type=current_app.config["COUNTER_REPOSITORY_TYPE"],
        )
    if isinstance(op_result, OperationError):
        error_vm: ErrorViewModel = op_result.error_vm
        return f"Error: {error_vm.message}\n Error Code: {error_vm.code}\n"

    return "Error: display_home_page() operation result is neither success nor error."


@bp.post("/increment")
def increment():
    app: ApplicationContainer = current_app.config["APP_CONTAINER"]
    op_result: OperationResult = app.counter_controller.handle_increment()

    if isinstance(op_result, OperationSuccess):
        return redirect(url_for("counter.display_home_page"))

    if isinstance(op_result, OperationError):
        error_vm: ErrorViewModel = op_result.error_vm
        flash(error_vm.message, "error")
        return redirect(url_for("counter.display_home_page"))

    flash("Something went wrong", "error")
    return redirect(url_for("display_home_page"))


@bp.post("/decrement")
def decrement():
    app: ApplicationContainer = current_app.config["APP_CONTAINER"]
    op_result: OperationResult = app.counter_controller.handle_decrement()

    if isinstance(op_result, OperationSuccess):
        return redirect(url_for("counter.display_home_page"))

    if isinstance(op_result, OperationError):
        error_vm: ErrorViewModel = op_result.error_vm
        flash(error_vm.message, "error")
        return redirect(url_for("counter.display_home_page"))

    flash("Something went wrong", "error")
    return redirect(url_for("display_home_page"))


@bp.post("/set")
def set():
    app: ApplicationContainer = current_app.config["APP_CONTAINER"]

    try:
        count = int(float(request.form["set-count"]))
    except ValueError:
        flash("Please enter a whole number between 0 and 100", "error")
        return redirect(url_for("counter.display_home_page"))

    op_result: OperationResult = app.counter_controller.handle_set(count)

    if isinstance(op_result, OperationSuccess):
        return redirect(url_for("counter.display_home_page"))

    if isinstance(op_result, OperationError):
        error_vm: ErrorViewModel = op_result.error_vm
        flash(error_vm.message, "error")
        return redirect(url_for("counter.display_home_page"))

    flash("Something went wrong", "error")
    return redirect(url_for("display_home_page"))
