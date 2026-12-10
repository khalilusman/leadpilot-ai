import hashlib
import json
import os
import uuid
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Annotated, Literal

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, EmailStr, StringConstraints
from sqlalchemy import DateTime, ForeignKey, String, Text, UniqueConstraint, create_engine, func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
from sqlalchemy.types import Uuid

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://leadpilot:leadpilot@localhost:5432/leadpilot",
)
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass


class Enquiry(Base):
    __tablename__ = "enquiries"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    source: Mapped[str] = mapped_column(String(20))
    customer_name: Mapped[str] = mapped_column(String(120))
    customer_email: Mapped[str] = mapped_column(String(320))
    subject: Mapped[str] = mapped_column(String(200))
    message: Mapped[str] = mapped_column(Text)
    idempotency_key: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), unique=True)
    request_hash: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(30), default="queued")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ProcessingJob(Base):
    __tablename__ = "processing_jobs"
    __table_args__ = (UniqueConstraint("enquiry_id", "job_type"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    enquiry_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("enquiries.id"))
    job_type: Mapped[str] = mapped_column(String(40), default="initial_triage")
    status: Mapped[str] = mapped_column(String(20), default="pending")
    attempts: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


NonEmptyName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
NonEmptySubject = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
EnquiryMessage = Annotated[str, StringConstraints(strip_whitespace=True, min_length=20, max_length=5000)]


class EnquiryInput(BaseModel):
    source: Literal["website", "api"]
    customer_name: NonEmptyName
    customer_email: EmailStr
    subject: NonEmptySubject
    message: EnquiryMessage


class EnquiryCreated(BaseModel):
    enquiry_id: uuid.UUID
    status: str


class EnquiryStatus(EnquiryCreated):
    created_at: datetime


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)  # Development only; use migrations later
    yield


app = FastAPI(title="LeadPilot AI", lifespan=lifespan)


def payload_hash(data: EnquiryInput) -> str:
    canonical = json.dumps(data.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


@app.post("/api/v1/enquiries", status_code=202, response_model=EnquiryCreated)
def create_enquiry(
    enquiry: EnquiryInput,
    idempotency_key: Annotated[uuid.UUID, Header(alias="Idempotency-Key")],
):
    digest = payload_hash(enquiry)
    new_id = uuid.uuid4()

    with SessionLocal.begin() as session:
        statement = (
            pg_insert(Enquiry)
            .values(
                id=new_id,
                **enquiry.model_dump(),
                idempotency_key=idempotency_key,
                request_hash=digest,
                status="queued",
            )
            .on_conflict_do_nothing(index_elements=[Enquiry.idempotency_key])
            .returning(Enquiry.id)
        )
        inserted_id = session.execute(statement).scalar_one_or_none()

        if inserted_id is not None:
            session.add(ProcessingJob(enquiry_id=inserted_id))
            # Both records commit together when this block exits.
            return EnquiryCreated(enquiry_id=inserted_id, status="queued")

        existing = session.execute(
            select(Enquiry.id, Enquiry.request_hash, Enquiry.status).where(
                Enquiry.idempotency_key == idempotency_key
            )
        ).one()

        if existing.request_hash != digest:
            raise HTTPException(status_code=409, detail="Key already used for a different enquiry")

        return EnquiryCreated(enquiry_id=existing.id, status=existing.status)


@app.get("/api/v1/enquiries/{enquiry_id}", response_model=EnquiryStatus)
def get_enquiry(enquiry_id: uuid.UUID):
    with SessionLocal() as session:
        enquiry = session.get(Enquiry, enquiry_id)
        if enquiry is None:
            raise HTTPException(status_code=404, detail="Enquiry not found")
        return EnquiryStatus(
            enquiry_id=enquiry.id, status=enquiry.status, created_at=enquiry.created_at
        )