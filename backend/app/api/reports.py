from datetime import datetime
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import current_user
from app.db import get_db
from app.models.core import User

router = APIRouter(tags=["reports"])


class ReportIn(BaseModel):
    target_type: str = Field(pattern="^(issue|post|chat_message|annotation|user)$")
    target_id: int
    reason: str = Field(min_length=3, max_length=500)


class ReportOut(BaseModel):
    id: int
    reporter_id: uuid.UUID | None
    target_type: str
    target_id: int
    reason: str
    status: str
    created_at: datetime


@router.post("/reports", response_model=ReportOut, status_code=201)
async def create_report(
    body: ReportIn,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
) -> ReportOut:
    result = await db.execute(
        text(
            """
            INSERT INTO reports (reporter_id, target_type, target_id, reason)
            VALUES (:reporter_id, :target_type, :target_id, :reason)
            RETURNING id, reporter_id, target_type, target_id, reason, status, created_at
            """
        ),
        {
            "reporter_id": user.id,
            "target_type": body.target_type,
            "target_id": body.target_id,
            "reason": body.reason.strip(),
        },
    )
    row = result.mappings().one()
    await db.commit()
    return ReportOut(**row)


@router.get("/admin/reports", response_model=list[ReportOut])
async def list_reports(
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ReportOut]:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    result = await db.execute(
        text(
            """
            SELECT id, reporter_id, target_type, target_id, reason, status, created_at
            FROM reports
            ORDER BY CASE WHEN status = 'open' THEN 0 ELSE 1 END, created_at DESC
            LIMIT 100
            """
        )
    )
    return [ReportOut(**row) for row in result.mappings().all()]
