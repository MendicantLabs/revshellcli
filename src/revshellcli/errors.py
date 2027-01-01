"""Typed CLI error classes mapped to stable exit codes and error codes."""


class RevShellError(Exception):
    exit_code = 1
    error_code = "internal_error"

    def __init__(self, message, details=None):
        super().__init__(message)
        self.message = message
        self.details = details or {}


class ValidationError(RevShellError):
    exit_code = 3
    error_code = "validation_error"


class TemplateNotFoundError(RevShellError):
    exit_code = 4
    error_code = "template_not_found"


class ConfigError(RevShellError):
    exit_code = 5
    error_code = "config_error"


class CatalogError(RevShellError):
    exit_code = 6
    error_code = "catalog_integrity_error"


class ScopeError(RevShellError):
    exit_code = 7
    error_code = "scope_error"


class AgentModeError(RevShellError):
    exit_code = 8
    error_code = "agent_mode_error"
