from datetime import datetime
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import current_user
from app.db import get_db
from app.models.core import User

router = APIRouter(tags=["reports"])


class ReportIn(BaseModel):
    target_type: str = Field(pattern="^(issue|post|chat_message|annotation|user)$")
    target_id: str
    reason: str = Field(min_length=3, max_length=500)

    @field_validator("target_id", mode="before")
    @classmethod
    def validate_target(cls, value):
        return str(value)

    @field_validator("target_id")
    @classmethod
    def validate_identifier(cls, value: str) -> str:
        if value.isdecimal() and len(value) <= 19:
            return value
        try:
            return str(uuid.UUID(value))
        except ValueError as exc:
            raise ValueError("Invalid target ID") from exc


class ReportOut(BaseModel):
    id: int
    reporter_id: uuid.UUID | None
    target_type: str
    target_id: str
    reason: str
    status: str
    created_at: datetime


class ReportUpdate(BaseModel):
    status: str = Field(pattern="^(resolved|dismissed|open)$")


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
            FROM reports r
            ORDER BY CASE WHEN status = 'open' THEN 0 ELSE 1 END,
              CASE WHEN target_type = 'issue' AND EXISTS (
                SELECT 1 FROM issues i WHERE i.id::text = r.target_id AND i.is_anonymous
              ) THEN 0 ELSE 1 END, created_at DESC
            LIMIT 100
            """
        )
    )
    return [ReportOut(**row) for row in result.mappings().all()]


@router.patch("/admin/reports/{report_id}")
async def update_report(
    report_id: int, body: ReportUpdate,
    user: User = Depends(current_user), db: AsyncSession = Depends(get_db),
) -> dict[str, bool]:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    result = await db.execute(text("""
        UPDATE reports SET status = :status, handled_by = :uid WHERE id = :id RETURNING id
    """), {"status": body.status, "uid": user.id, "id": report_id})
    if result.scalar_one_or_none() is None:
        raise HTTPException(status_code=404, detail="Report not found")
    await db.execute(text("""
        INSERT INTO audit_log (actor_id, action, target) VALUES (:uid, :action, :target)
    """), {"uid": user.id, "action": "report_" + body.status, "target": str(report_id)})
    await db.commit()
    return {"ok": True}
