"""User-facing eval errors (no stack traces at the CLI)."""


class EvalError(Exception):
    """Clear, printable failure for missing paths / empty runs."""
