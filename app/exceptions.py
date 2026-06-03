"""Custom exception classes and global error handlers.

Defines application-specific exceptions with consistent error response format.
All exceptions are caught and transformed into proper HTTP responses with
meaningful error messages and appropriate status codes.
"""

import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

logger = logging.getLogger(__name__)


class AddressBookException(Exception):
    """Base exception for the address book application."""

    def __init__(
        self,
        message: str,
        status_code: int = 500,
        error_code: str = "INTERNAL_ERROR",
    ) -> None:
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        super().__init__(self.message)


class AddressNotFoundError(AddressBookException):
    """Raised when an address with the given ID does not exist."""

    def __init__(self, address_id: int) -> None:
        super().__init__(
            message=f"Address with id {address_id} not found",
            status_code=404,
            error_code="ADDRESS_NOT_FOUND",
        )


class InvalidSearchParametersError(AddressBookException):
    """Raised when proximity search parameters are invalid."""

    def __init__(self, message: str) -> None:
        super().__init__(
            message=message,
            status_code=422,
            error_code="INVALID_SEARCH_PARAMS",
        )


def register_exception_handlers(app: FastAPI) -> None:
    """Register global exception handlers on the FastAPI application."""

    @app.exception_handler(AddressBookException)
    async def address_book_exception_handler(
        request: Request, exc: AddressBookException
    ) -> JSONResponse:
        """Handle all application-specific exceptions."""
        logger.warning(
            "Application error: %s (status=%d, code=%s, path=%s)",
            exc.message,
            exc.status_code,
            exc.error_code,
            request.url.path,
        )
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error_code": exc.error_code,
                "message": exc.message,
            },
        )

    @app.exception_handler(SQLAlchemyError)
    async def sqlalchemy_exception_handler(
        request: Request, exc: SQLAlchemyError
    ) -> JSONResponse:
        """Handle database errors without leaking internal details."""
        logger.error(
            "Database error on %s %s: %s",
            request.method,
            request.url.path,
            str(exc),
            exc_info=True,
        )
        return JSONResponse(
            status_code=500,
            content={
                "error_code": "DATABASE_ERROR",
                "message": "A database error occurred. Please try again later.",
            },
        )

    @app.exception_handler(Exception)
    async def generic_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        """Catch-all handler for unexpected errors."""
        logger.exception(
            "Unhandled exception on %s %s",
            request.method,
            request.url.path,
        )
        return JSONResponse(
            status_code=500,
            content={
                "error_code": "INTERNAL_ERROR",
                "message": "An unexpected error occurred.",
            },
        )
