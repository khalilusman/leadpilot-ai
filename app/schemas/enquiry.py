"""What the API accepts (EnquiryInput) and what it returns (EnquiryCreated, EnquiryStatus)."""

import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, EmailStr, StringConstraints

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
