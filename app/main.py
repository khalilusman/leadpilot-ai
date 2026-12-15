"""Creates the FastAPI app: startup (lifespan) and routes. Nothing else."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import models  # noqa: F401  (imports the models so create_all knows about the tables)
from app.api.v1.enquiries import router as enquiries_router
from app.db.base import Base
from app.db.session import engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)  # Development only; replace with migrations (Alembic) later
    yield


app = FastAPI(title="LeadPilot AI", lifespan=lifespan)
app.include_router(enquiries_router)
