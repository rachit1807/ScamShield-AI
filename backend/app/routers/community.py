import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from ..models import Feedback, Report, Scan, User, Vote
from ..schemas import FeedbackIn, Moderation, Proof
from ..security import Admin, CurrentUser, DB, OptionalUser, decode, digest
from ..services.privacy import csv_content, sanitize

router = APIRouter(tags=["community and administration"])


def checked(payload, user, database):
    claims = decode(payload.token, "proof")
    if claims["sha"] != digest(payload.text) or claims["uid"] != (
        user.id if user else None
    ):
        raise HTTPException(403, "This result does not match your active scan")
    if user:
        scan = database.get(Scan, claims["event"])
        if not scan or scan.user_id != user.id or digest(scan.text) != claims["sha"]:
            raise HTTPException(409, "This scan has changed. Open your updated result.")
    return claims


def save_feedback(database, row):
    existing = database.scalar(
        select(Feedback).where(
            Feedback.event_id == row.event_id, Feedback.actor == row.actor
        )
    )
    if existing:
        existing.correct = row.correct
    else:
        database.add(row)
    try:
        database.commit()
    except IntegrityError as exc:
        raise HTTPException(
            409, "Feedback changed concurrently. Please retry."
        ) from exc


@router.post("/feedback", status_code=204)
def feedback(payload: FeedbackIn, database: DB, user: OptionalUser):
    claims = checked(payload, user, database)
    owned = database.get(Scan, claims["event"]) if user else None
    save_feedback(
        database,
        Feedback(
            event_id=claims["event"],
            actor=f"user:{user.id}" if user else "guest",
            scan_id=owned.id if owned else None,
            text=sanitize(payload.text),
            category=claims["category"],
            kind=claims["mode"],
            verdict=claims["verdict"],
            correct=payload.correct,
        ),
    )


def report_view(row):
    return {
        "id": row.id,
        "text": row.text,
        "category": row.category,
        "pattern": row.pattern,
        "status": row.status,
        "created": row.created.isoformat() + "Z",
    }


@router.post("/community/reports", status_code=201)
def report(payload: Proof, database: DB, user: CurrentUser):
    claims = checked(payload, user, database)
    if claims["verdict"] == "Safe":
        raise HTTPException(422, "Use feedback to flag a possible missed scam")
    cleaned = sanitize(payload.text)
    normalized = re.sub(r"[^\w\[\]]+", " ", cleaned.casefold()).strip()
    pattern = digest(claims["category"] + ":" + normalized)
    row = Report(
        user_id=user.id, text=cleaned, category=claims["category"], pattern=pattern
    )
    database.add(row)
    try:
        database.commit()
    except IntegrityError as exc:
        raise HTTPException(409, "You already reported this pattern") from exc
    return report_view(row)


@router.get("/community/trending")
def trending(
    database: DB,
    category: Annotated[str, Query(max_length=50)] = "",
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
):
    query = select(
        Report.pattern,
        func.max(Report.id).label("latest_id"),
        func.count().label("reports"),
        func.max(Report.created).label("latest"),
    ).where(Report.status == "approved")
    if category:
        query = query.where(Report.category == category)
    groups = query.group_by(Report.pattern).subquery()
    votes = (
        select(Vote.pattern, func.count().label("votes"))
        .group_by(Vote.pattern)
        .subquery()
    )
    result = database.execute(
        select(Report, groups.c.reports, func.coalesce(votes.c.votes, 0))
        .join(groups, Report.id == groups.c.latest_id)
        .outerjoin(votes, Report.pattern == votes.c.pattern)
        .order_by(groups.c.latest.desc(), Report.id.desc())
        .offset(offset)
        .limit(limit)
    )
    return {
        "items": [
            {**report_view(row), "reports": count, "votes": upvotes}
            for row, count, upvotes in result
        ],
        "total": database.scalar(select(func.count()).select_from(groups)),
    }


@router.post("/community/trending/{pattern}/vote", status_code=204)
def vote(pattern: str, database: DB, user: CurrentUser):
    if not database.scalar(
        select(Report.id)
        .where(Report.pattern == pattern, Report.status == "approved")
        .limit(1)
    ):
        raise HTTPException(404, "Pattern not found")
    database.add(Vote(pattern=pattern, user_id=user.id))
    try:
        database.commit()
    except IntegrityError:
        database.rollback()


@router.get("/admin/reports")
def all_reports(
    database: DB,
    admin: Admin,
    offset: Annotated[int, Query(ge=0)] = 0,
    status: str = "",
):
    query = select(Report)
    if status:
        query = query.where(Report.status == status)
    return {
        "items": [
            report_view(row)
            for row in database.scalars(
                query.order_by(Report.created.desc()).offset(offset).limit(50)
            )
        ],
        "total": database.scalar(select(func.count()).select_from(query.subquery())),
    }


@router.patch("/admin/reports/{report_id}")
def moderate(report_id: int, payload: Moderation, database: DB, admin: Admin):
    row = database.get(Report, report_id)
    if row is None:
        raise HTTPException(404, "Report not found")
    row.status = payload.status
    database.commit()
    return report_view(row)


@router.get("/admin/stats")
def stats(database: DB, admin: Admin):
    return {
        "users": database.scalar(select(func.count()).select_from(User)),
        "scans": database.scalar(select(func.count()).select_from(Scan)),
        "reports": database.scalar(select(func.count()).select_from(Report)),
        "feedback": database.scalar(select(func.count()).select_from(Feedback)),
    }


@router.get("/admin/scans")
def review_scans(database: DB, admin: Admin, offset: Annotated[int, Query(ge=0)] = 0):
    rows = database.scalars(
        select(Scan)
        .order_by(Scan.created.desc(), Scan.id.desc())
        .offset(offset)
        .limit(30)
    )
    return {
        "items": [
            {
                "id": row.id,
                "text": sanitize(row.text)[:250],
                "verdict": row.verdict,
                "category": row.category,
                "score": row.score,
            }
            for row in rows
        ],
        "total": database.scalar(select(func.count()).select_from(Scan)),
    }


@router.post("/admin/scans/{scan_id}/wrong", status_code=204)
def mark_wrong(scan_id: str, database: DB, admin: Admin):
    scan = database.get(Scan, scan_id)
    if scan is None:
        raise HTTPException(404, "Scan not found")
    save_feedback(
        database,
        Feedback(
            event_id=scan.id,
            actor=f"admin:{admin.id}",
            scan_id=scan.id,
            text=sanitize(scan.text),
            category=scan.category,
            kind=scan.kind,
            verdict=scan.verdict,
            correct=False,
            admin=True,
        ),
    )


@router.get("/admin/feedback/export")
def export_feedback(database: DB, admin: Admin):
    rows = database.scalars(
        select(Feedback).order_by(Feedback.created.desc()).limit(10000)
    )
    output = csv_content(
        [
            "created",
            "text",
            "kind",
            "category",
            "predicted_verdict",
            "correct",
            "moderator",
            "label",
        ],
        (
            (
                row.created.isoformat() + "Z",
                row.text,
                row.kind,
                row.category,
                row.verdict,
                row.correct,
                row.admin,
                "",
            )
            for row in rows
        ),
    )
    return Response(
        output,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="feedback.csv"'},
    )


@lru_cache
def content():
    return json.loads(
        (Path(__file__).parents[1] / "data/awareness.json").read_text(encoding="utf8")
    )


@router.get("/library")
def library():
    return content()["library"]


@router.get("/quiz")
def quiz():
    return [
        {
            key: value
            for key, value in item.items()
            if key not in {"answer", "explanation"}
        }
        for item in content()["quiz"]
    ]


@router.post("/quiz/{question_id}/answer")
def quiz_answer(question_id: int, choice: Annotated[int, Query(ge=0, le=2)]):
    item = next((item for item in content()["quiz"] if item["id"] == question_id), None)
    if item is None:
        raise HTTPException(404, "Question not found")
    return {
        "correct": item["answer"] == choice,
        "answer": item["answer"],
        "explanation": item["explanation"],
    }
