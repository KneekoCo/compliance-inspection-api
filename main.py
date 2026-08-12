"""
Compliance Inspection API
A small REST API for recording and tracking regulated equipment inspections.

Run locally:
    uvicorn main:app --reload

Then open http://127.0.0.1:8000/docs
"""

from datetime import datetime, timezone
from enum import Enum
from typing import Optional
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

# In a real service this would come from an environment variable.
# Kept as a constant here so the docs can show a working example.
API_TOKEN = "demo-token-replace-me"

app = FastAPI(
    title="Compliance Inspection API",
    version="1.0.0",
    description="Record and track regulated equipment inspections.",
)

bearer = HTTPBearer(auto_error=False)


def require_token(
    creds: Optional[HTTPAuthorizationCredentials] = Depends(bearer),
) -> str:
    """Reject any request without a valid bearer token."""
    if creds is None or creds.credentials != API_TOKEN:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid bearer token.",
        )
    return creds.credentials


# ---------------------------------------------------------------- models


class InspectionStatus(str, Enum):
    pending = "pending"
    passed = "passed"
    failed = "failed"


class InspectionCreate(BaseModel):
    asset_id: str = Field(..., min_length=1, max_length=64, examples=["MP36PH-3C-08"])
    inspection_type: str = Field(
        ..., min_length=1, max_length=64, examples=["cab_signal_92_day"]
    )
    inspector: str = Field(..., min_length=1, max_length=128, examples=["N. Sorensen"])
    notes: Optional[str] = Field(None, max_length=1000)


class InspectionUpdate(BaseModel):
    status: InspectionStatus
    notes: Optional[str] = Field(None, max_length=1000)


class Inspection(BaseModel):
    id: str
    asset_id: str
    inspection_type: str
    inspector: str
    status: InspectionStatus
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime


class InspectionList(BaseModel):
    data: list[Inspection]
    total: int
    limit: int
    offset: int


# In-memory store. Resets when the server restarts, which is fine for a sample.
DB: dict[str, Inspection] = {}


# ------------------------------------------------------------- endpoints


@app.post("/v1/inspections", response_model=Inspection, status_code=201, tags=["Inspections"])
def create_inspection(body: InspectionCreate, _: str = Depends(require_token)):
    """Create a new inspection record. New records always start as `pending`."""
    now = datetime.now(timezone.utc)
    record = Inspection(
        id=f"insp_{uuid4().hex[:12]}",
        status=InspectionStatus.pending,
        created_at=now,
        updated_at=now,
        **body.model_dump(),
    )
    DB[record.id] = record
    return record


@app.get("/v1/inspections", response_model=InspectionList, tags=["Inspections"])
def list_inspections(
    status_filter: Optional[InspectionStatus] = Query(None, alias="status"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    _: str = Depends(require_token),
):
    """List inspections, newest first. Optionally filter by status."""
    items = list(DB.values())
    if status_filter is not None:
        items = [i for i in items if i.status == status_filter]
    items.sort(key=lambda i: i.created_at, reverse=True)
    return InspectionList(
        data=items[offset : offset + limit],
        total=len(items),
        limit=limit,
        offset=offset,
    )


@app.get("/v1/inspections/{inspection_id}", response_model=Inspection, tags=["Inspections"])
def get_inspection(inspection_id: str, _: str = Depends(require_token)):
    """Retrieve a single inspection by ID."""
    record = DB.get(inspection_id)
    if record is None:
        raise HTTPException(404, f"No inspection with id '{inspection_id}'.")
    return record


@app.patch("/v1/inspections/{inspection_id}", response_model=Inspection, tags=["Inspections"])
def update_inspection(
    inspection_id: str, body: InspectionUpdate, _: str = Depends(require_token)
):
    """Update an inspection's status, and optionally its notes."""
    record = DB.get(inspection_id)
    if record is None:
        raise HTTPException(404, f"No inspection with id '{inspection_id}'.")

    record.status = body.status
    if body.notes is not None:
        record.notes = body.notes
    record.updated_at = datetime.now(timezone.utc)
    DB[inspection_id] = record
    return record
