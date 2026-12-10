from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from src.api import health, rentals, scooters, users, zones
from src.errors import AppError

app = FastAPI(title="S-Rent")
app.include_router(health.router)
app.include_router(users.router)
app.include_router(zones.router)
app.include_router(rentals.router)
app.include_router(scooters.router)


@app.exception_handler(AppError)
def handle_app_error(request: Request, error: AppError):
    return JSONResponse(
        status_code=error.status_code, content={"detail": error.message}
    )


@app.exception_handler(IntegrityError)
def handle_integrity_error(request: Request, error: IntegrityError):
    return JSONResponse(
        status_code=409,
        content={"detail": "Дані суперечать обмеженням бази даних"},
    )
