"""HTTP routes for enquiries. They translate HTTP to service calls and service errors to status codes."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException

from app.db.session import Session, get_session
from app.schemas.enquiry import EnquiryCreated, EnquiryInput, EnquiryStatus
from app.services import enquiry_service
from app.services.errors import EnquiryNotFound, IdempotencyConflict

router = APIRouter()


@router.post("/api/v1/enquiries", status_code=202, response_model=EnquiryCreated)
def create_enquiry(
    enquiry: EnquiryInput,
    idempotency_key: Annotated[uuid.UUID, Header(alias="Idempotency-Key")],
    session: Annotated[Session, Depends(get_session)],
):
    try:
        return enquiry_service.create_enquiry(session, enquiry, idempotency_key)
    except IdempotencyConflict:
        raise HTTPException(status_code=409, detail="Key already used for a different enquiry")


@router.get("/api/v1/enquiries/{enquiry_id}", response_model=EnquiryStatus)
def get_enquiry(
    enquiry_id: uuid.UUID,
    session: Annotated[Session, Depends(get_session)],
):
    try:
        return enquiry_service.get_enquiry(session, enquiry_id)
    except EnquiryNotFound:
        raise HTTPException(status_code=404, detail="Enquiry not found")
