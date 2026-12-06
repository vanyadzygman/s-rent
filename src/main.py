from fastapi import FastAPI

from src.api import health

app = FastAPI(title="S-Rent")
app.include_router(health.router)
