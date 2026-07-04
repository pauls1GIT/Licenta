from __future__ import annotations


class AppError(Exception):
    def __init__(self, error_code: str, message: str, status_code: int = 400, details: dict | None = None) -> None:
        super().__init__(message)
        self.error_code = error_code
        self.message = message
        self.status_code = status_code
        self.details = details or {}


class ValidationError(AppError):
    def __init__(self, message: str, details: dict | None = None) -> None:
        super().__init__("VALIDATION_ERROR", message, 400, details)


class AuthenticationError(AppError):
    def __init__(self, message: str = "Invalid credentials") -> None:
        super().__init__("AUTHENTICATION_ERROR", message, 401)


class NotFoundError(AppError):
    def __init__(self, resource: str = "Resource") -> None:
        super().__init__("NOT_FOUND", f"{resource} not found", 404)


class ConflictError(AppError):
    def __init__(self, message: str) -> None:
        super().__init__("CONFLICT", message, 409)


class PrerequisiteNotMetError(AppError):
    def __init__(self, module_id: str) -> None:
        super().__init__("PREREQUISITE_NOT_MET", f"Prerequisites for module '{module_id}' are not yet completed", 422)


class ModuleVersionMismatchError(AppError):
    def __init__(self, module_id: str) -> None:
        super().__init__("MODULE_VERSION_MISMATCH", f"Module '{module_id}' definition has been updated; existing progress may be stale", 409)


class AttemptAlreadyCompletedError(AppError):
    def __init__(self) -> None:
        super().__init__("ATTEMPT_ALREADY_COMPLETED", "This module attempt is already completed", 409)


class ModuleNotCompletedError(AppError):
    def __init__(self, module_id: str) -> None:
        super().__init__("MODULE_NOT_COMPLETED", f"Module '{module_id}' has not been completed yet", 422)

