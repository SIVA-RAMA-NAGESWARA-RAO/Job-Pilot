import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import routes_health
from app.config import get_settings
from app.db import init_db

logging.basicConfig(level=get_settings().log_level)


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="JobPilot", version="0.1.0", lifespan=lifespan)
app.include_router(routes_health.router)
# M2+: routes_jobs, routes_agent, routes_evals
