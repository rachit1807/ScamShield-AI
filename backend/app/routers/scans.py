from datetime import date, datetime, time, timedelta
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import Response
from sqlalchemy import delete, func, select, update
from starlette.concurrency import run_in_threadpool

from ..config import settings
from ..models import Feedback, Scan, now
from ..schemas import Language, MessageIn, URLIn
from ..security import CurrentUser, DB, OptionalUser, encode, digest
from ..services import analysis
from ..services.ocr import extract
from ..services.privacy import csv_content

router = APIRouter(tags=["scans"])


def proof_for(result, user, kind, identifier):
    return encode(
        "proof",
        timedelta(hours=2),
        event=identifier,
        category=result["category"],
        verdict=result["verdict"],
        uid=user.id if user else None,
        mode=kind,
        sha=digest(result["text"]),
    )


def result_for(database, user, kind, result, language):
    identifier = str(uuid4())
    if user:
        database.add(
            Scan(
                id=identifier,
                user_id=user.id,
                kind=kind,
                text=result["text"],
                category=result["category"],
                verdict=result["verdict"],
                score=result["score"],
                result=result,
            )
        )
        database.commit()
    token = proof_for(result, user, kind, identifier)
    return {
        **result,
        "scan_id": identifier if user else None,
        "kind": kind,
        "token": token,
        "language": language,
    }


@router.post("/analyze/message")
def scan_message(payload: MessageIn, database: DB, user: OptionalUser):
    return result_for(
        database,
        user,
        "message",
        analysis.message(payload.text, payload.unknown_sender),
        payload.language,
    )


@router.post("/analyze/url")
def scan_url(payload: URLIn, database: DB, user: OptionalUser):
    try:
        result = analysis.url(payload.url)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return result_for(database, user, "url", result, payload.language)


@router.post("/analyze/screenshot")
async def scan_screenshot(
    database: DB,
    user: OptionalUser,
    file: Annotated[UploadFile, File()],
    language: Annotated[Language, Form()] = "en",
):
    if file.content_type not in {"image/png", "image/jpeg", "image/webp"}:
        raise HTTPException(415, "Use a PNG, JPEG or WebP screenshot")
    data = await file.read(settings().max_upload + 1)
    await file.close()
    if len(data) > settings().max_upload:
        raise HTTPException(413, "Screenshot must be at most 5 MB")
    text = await run_in_threadpool(extract, data)
    result = await run_in_threadpool(analysis.message, text)
    return await run_in_threadpool(
        result_for, database, user, "screenshot", result, language
    )


def scan_row(scan, detail=False):
    return {
        "id": scan.id,
        "text": scan.text if detail else scan.text[:180],
        "kind": scan.kind,
        "category": scan.category,
        "verdict": scan.verdict,
        "score": scan.score,
        "created": scan.created.isoformat() + "Z",
        **({"result": scan.result} if detail else {}),
    }


def history_query(user, q, verdict, category, start, end):
    if start and end and start > end:
        raise HTTPException(422, "Start date must be before end date")
    statement = select(Scan).where(Scan.user_id == user.id)
    if q:
        statement = statement.where(Scan.text.icontains(q, autoescape=True))
    if verdict:
        statement = statement.where(Scan.verdict == verdict)
    if category:
        statement = statement.where(Scan.category == category)
    if start:
        statement = statement.where(Scan.created >= datetime.combine(start, time.min))
    if end:
        statement = statement.where(Scan.created <= datetime.combine(end, time.max))
    return statement.order_by(Scan.created.desc(), Scan.id.desc())


Verdict = Literal["Safe", "Suspicious", "Dangerous"]
Search = Annotated[str, Query(max_length=120)]
Category = Annotated[str, Query(max_length=50)]


@router.get("/history")
def history(
    database: DB,
    user: CurrentUser,
    q: Search = "",
    verdict: Verdict | None = None,
    category: Category = "",
    start: date | None = None,
    end: date | None = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
):
    query = history_query(user, q, verdict, category, start, end)
    total = database.scalar(
        select(func.count()).select_from(query.order_by(None).subquery())
    )
    return {
        "items": [
            scan_row(scan)
            for scan in database.scalars(query.offset(offset).limit(limit))
        ],
        "total": total,
    }


@router.get("/history/export")
def export(
    database: DB,
    user: CurrentUser,
    q: Search = "",
    verdict: Verdict | None = None,
    category: Category = "",
    start: date | None = None,
    end: date | None = None,
):
    scans = database.scalars(
        history_query(user, q, verdict, category, start, end).limit(10000)
    )
    output = csv_content(
        ["date", "kind", "verdict", "category", "score", "text"],
        (
            (
                scan.created.isoformat() + "Z",
                scan.kind,
                scan.verdict,
                scan.category,
                scan.score,
                scan.text,
            )
            for scan in scans
        ),
    )
    return Response(
        output,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="scan-history.csv"'},
    )


def owned_scan(database, user, scan_id):
    scan = database.get(Scan, str(scan_id))
    if not scan or scan.user_id != user.id:
        raise HTTPException(404, "Scan not found")
    return scan


@router.get("/history/{scan_id}")
def history_detail(scan_id: str, database: DB, user: CurrentUser):
    scan = owned_scan(database, user, scan_id)
    return {
        **scan_row(scan, detail=True),
        "token": proof_for(scan.result, user, scan.kind, scan.id),
    }


@router.patch("/history/{scan_id}")
def revise_scan(scan_id: str, payload: MessageIn, database: DB, user: CurrentUser):
    scan = owned_scan(database, user, scan_id)
    try:
        if scan.kind == "url":
            if len(payload.text) > 2048:
                raise ValueError("URL must be at most 2,048 characters")
            result = analysis.url(payload.text)
        else:
            result = analysis.message(payload.text, payload.unknown_sender)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    updated = database.execute(
        update(Scan)
        .where(
            Scan.id == scan.id,
            Scan.user_id == user.id,
            Scan.text == scan.text,
            Scan.created == scan.created,
        )
        .values(
            text=result["text"],
            category=result["category"],
            verdict=result["verdict"],
            score=result["score"],
            result=result,
            created=now(),
        )
    )
    if updated.rowcount != 1:
        raise HTTPException(409, "This scan was changed. Reload it and try again.")
    database.execute(delete(Feedback).where(Feedback.scan_id == scan.id))
    database.commit()
    return {
        **scan_row(scan, detail=True),
        "token": proof_for(result, user, scan.kind, scan.id),
    }


@router.delete("/history/{scan_id}", status_code=204)
def remove_scan(scan_id: str, database: DB, user: CurrentUser):
    database.delete(owned_scan(database, user, scan_id))
    database.commit()


@router.get("/dashboard")
def dashboard(database: DB, user: CurrentUser):
    counts = dict(
        database.execute(
            select(Scan.verdict, func.count())
            .where(Scan.user_id == user.id)
            .group_by(Scan.verdict)
        ).all()
    )
    categories = [
        {"category": category, "count": count}
        for category, count in database.execute(
            select(Scan.category, func.count().label("total"))
            .where(Scan.user_id == user.id, Scan.verdict != "Safe")
            .group_by(Scan.category)
            .order_by(func.count().desc(), Scan.category)
        )
    ]
    days = [now().date() - timedelta(days=days_ago) for days_ago in range(29, -1, -1)]
    day = func.date(Scan.created)
    activity = {
        str(row[0]): (row[1], row[2])
        for row in database.execute(
            select(day, func.count(), func.avg(Scan.score))
            .where(
                Scan.user_id == user.id,
                Scan.created >= datetime.combine(days[0], time.min),
            )
            .group_by(day)
        )
    }
    recent = database.scalars(
        select(Scan)
        .where(Scan.user_id == user.id)
        .order_by(Scan.created.desc())
        .limit(5)
    )
    return {
        "total": sum(counts.values()),
        "safe": counts.get("Safe", 0),
        "dangerous": counts.get("Dangerous", 0),
        "suspicious": counts.get("Suspicious", 0),
        "most_common": categories[0]["category"] if categories else None,
        "categories": categories,
        "recent": [scan_row(scan) for scan in recent],
        "timeline": [
            {
                "date": str(item),
                "count": activity.get(str(item), (0, None))[0],
                "average": (
                    round(activity[str(item)][1], 1) if str(item) in activity else None
                ),
            }
            for item in days
        ],
    }
