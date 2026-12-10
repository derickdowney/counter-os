from dataclasses import dataclass

from opentelemetry import trace

from counter_os.application.dtos.counter_response import CounterResponse
from counter_os.application.dtos.counter_set_request import CounterSetRequest
from counter_os.application.dtos.error_response import ErrorCode, ErrorResponse
from counter_os.application.result import Error, Result, Success
from counter_os.application.use_cases.counter_decrement_use_case import (
    CounterDecrementUseCase,
)
from counter_os.application.use_cases.counter_get_use_case import CounterGetUseCase
from counter_os.application.use_cases.counter_increment_use_case import (
    CounterIncrementUseCase,
)
from counter_os.application.use_cases.counter_set_use_case import CounterSetUseCase
from counter_os.interfaces.operation_result import (
    OperationError,
    OperationResult,
    OperationSuccess,
)
from counter_os.interfaces.presenters.counter_presenter import CounterPresenter
from counter_os.interfaces.view_models.counter_view_model import CounterViewModel
from counter_os.interfaces.view_models.error_view_model import ErrorViewModel

tracer = trace.get_tracer("counter_os.controller")


def _record_outcome(op_result: OperationResult) -> OperationResult:
    """Annotate the current counter span with the operation's outcome."""
    span = trace.get_current_span()
    if isinstance(op_result, OperationSuccess):
        span.set_attribute("app.counter.outcome", "success")
        if isinstance(op_result.success_vm, CounterViewModel):
            span.set_attribute("app.counter.value", op_result.success_vm.current_count)
    elif isinstance(op_result, OperationError):
        # Domain rule rejections are expected, so the span status stays unset.
        span.set_attribute("app.counter.outcome", "rejected")
        if op_result.error_vm.code is not None:
            span.set_attribute("app.error.code", op_result.error_vm.code)
    return op_result


@dataclass
class CounterController:
    increment_use_case: CounterIncrementUseCase
    decrement_use_case: CounterDecrementUseCase
    get_use_case: CounterGetUseCase
    set_use_case: CounterSetUseCase
    presenter: CounterPresenter

    def handle_increment(self) -> OperationResult:
        with tracer.start_as_current_span("counter.increment") as span:
            span.set_attribute("app.counter.operation", "increment")
            return _record_outcome(self._handle_increment())

    def _handle_increment(self) -> OperationResult:
        result: Result = self.increment_use_case.execute()

        if isinstance(result, Success) and isinstance(
            result.success_response, CounterResponse
        ):
            success_vm: CounterViewModel = self.presenter.present_counter_response(
                result.success_response
            )
            return OperationSuccess(success_vm)

        if isinstance(result, Error):
            error_vm: ErrorViewModel = self.presenter.present_error_response(
                result.error_response
            )
            return OperationError(error_vm)

        raise TypeError(f"Unexpected result type: {type(result).__name__}")

    def handle_decrement(self) -> OperationResult:
        with tracer.start_as_current_span("counter.decrement") as span:
            span.set_attribute("app.counter.operation", "decrement")
            return _record_outcome(self._handle_decrement())

    def _handle_decrement(self) -> OperationResult:
        result: Result = self.decrement_use_case.execute()

        if isinstance(result, Success) and isinstance(
            result.success_response, CounterResponse
        ):
            success_vm: CounterViewModel = self.presenter.present_counter_response(
                result.success_response
            )
            return OperationSuccess(success_vm)

        if isinstance(result, Error):
            error_vm: ErrorViewModel = self.presenter.present_error_response(
                result.error_response
            )
            return OperationError(error_vm)

        raise TypeError(f"Unexpected result type: {type(result).__name__}")

    def handle_get(self) -> OperationResult:
        with tracer.start_as_current_span("counter.get") as span:
            span.set_attribute("app.counter.operation", "get")
            return _record_outcome(self._handle_get())

    def _handle_get(self) -> OperationResult:
        result: Result = self.get_use_case.execute()

        if isinstance(result, Success) and isinstance(
            result.success_response, CounterResponse
        ):
            success_vm: CounterViewModel = self.presenter.present_counter_response(
                result.success_response
            )
            return OperationSuccess(success_vm)

        if isinstance(result, Error):
            error_vm: ErrorViewModel = self.presenter.present_error_response(
                result.error_response
            )
            return OperationError(error_vm)

        raise TypeError(f"Unexpected result type: {type(result).__name__}")

    def handle_set(self, count: int) -> OperationResult:
        with tracer.start_as_current_span("counter.set") as span:
            span.set_attribute("app.counter.operation", "set")
            span.set_attribute("app.counter.requested_value", count)
            return _record_outcome(self._handle_set(count))

    def _handle_set(self, count: int) -> OperationResult:
        try:
            request: CounterSetRequest = CounterSetRequest(count)
            result: Result = self.set_use_case.execute(request)

            if isinstance(result, Success) and isinstance(
                result.success_response, CounterResponse
            ):
                success_vm: CounterViewModel = self.presenter.present_counter_response(
                    result.success_response
                )
                return OperationSuccess(success_vm)

            if isinstance(result, Error):
                error_vm: ErrorViewModel = self.presenter.present_error_response(
                    result.error_response
                )
                return OperationError(error_vm)

            raise TypeError(f"Unexpected result type: {type(result).__name__}")

        except ValueError as e:
            error_vm: ErrorViewModel = self.presenter.present_error_response(
                ErrorResponse(message=str(e), code=ErrorCode.VALIDATION_ERROR)
            )
            return OperationError(error_vm)
