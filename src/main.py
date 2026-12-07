from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from src.api import health
from src.errors import AppError

app = FastAPI(title="S-Rent")
app.include_router(health.router)


@app.exception_handler(AppError)
def handle_app_error(request: Request | None, error: AppError):
    return JSONResponse(
        status_code=error.status_code, content={"detail": error.message}
    )


@app.exception_handler(IntegrityError)
def handle_integrity_error(request: Request | None, error: IntegrityError):
    constraint_name = getattr(
        getattr(error.orig, "diag", None),
        "constraint_name",
        None,
    )

    return JSONResponse(
        status_code=409,
        content={
            "detail": "Дані суперечать обмеженням бази даних",
            "constraint": constraint_name,
        },
    )
