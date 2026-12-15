"""Business rules for enquiries. Any caller (HTTP route, worker, agent) uses these functions."""

import hashlib
import json
import uuid

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.models.enquiry import Enquiry, ProcessingJob
from app.schemas.enquiry import EnquiryCreated, EnquiryInput, EnquiryStatus
from app.services.errors import EnquiryNotFound, IdempotencyConflict


def payload_hash(data: EnquiryInput) -> str:
    canonical = json.dumps(data.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def create_enquiry(
    session: Session, enquiry: EnquiryInput, idempotency_key: uuid.UUID
) -> EnquiryCreated:
    """Save the enquiry and its first job exactly once.

    Raises IdempotencyConflict if the key was already used for a different enquiry.
    """
    digest = payload_hash(enquiry)
    new_id = uuid.uuid4()

    with session.begin():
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
            raise IdempotencyConflict(idempotency_key)

        return EnquiryCreated(enquiry_id=existing.id, status=existing.status)


def get_enquiry(session: Session, enquiry_id: uuid.UUID) -> EnquiryStatus:
    """Return one enquiry's status. Raises EnquiryNotFound if the id does not exist."""
    with session.begin():
        enquiry = session.get(Enquiry, enquiry_id)
        if enquiry is None:
            raise EnquiryNotFound(enquiry_id)
        return EnquiryStatus(
            enquiry_id=enquiry.id, status=enquiry.status, created_at=enquiry.created_at
        )
