"""HTTP API qatlami (FastAPI): kesh (cache-aside), /stats va invalidatsiya bilan."""
from __future__ import annotations

from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Callable

from fastapi import FastAPI, Header, HTTPException, Query, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel

from hotel_booking.api_cache import AvailabilityCache
from hotel_booking.notifications import NotificationCounts
from hotel_booking.reservations import BookingService, DateRange, Guest
from hotel_booking.rooms import Room


class ReserveRequest(BaseModel):
    guest_name: str
    guest_email: str
    room_number: str
    check_in: date
    check_out: date


@dataclass
class ApiStats:
    searches: int = 0
    cache_hits: int = 0
    cache_misses: int = 0


def _paginate_rooms(
    rooms: list[dict[str, object]],
    limit: int,
    after: str | None,
) -> dict[str, object]:
    filtered = [r for r in rooms if after is None or str(r["number"]) > after]
    page = filtered[:limit]
    next_after = str(page[-1]["number"]) if len(filtered) > limit and page else None
    return {"rooms": page, "next_after": next_after}


def create_app(
    service: BookingService,
    cache: AvailabilityCache | None = None,
    get_db_queries: Callable[[], int] | None = None,
    get_notification_counts: Callable[[], NotificationCounts] | None = None,
    on_shutdown: Callable[[], None] | None = None,
    openapi_path: Path | None = None,
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        yield
        if on_shutdown is not None:
            on_shutdown()

    app = FastAPI(title="Mehmonxona bron qilish API", version="0.10.0", lifespan=lifespan)
    spec_path = openapi_path or Path(__file__).resolve().parent.parent / "docs" / "openapi.yaml"
    stats = ApiStats()

    @app.get("/openapi.yaml", include_in_schema=False)
    def get_openapi_yaml() -> FileResponse:
        if not spec_path.exists():
            raise HTTPException(status_code=404, detail="openapi.yaml topilmadi")
        return FileResponse(spec_path, media_type="application/yaml")

    @app.get("/stats")
    def get_stats() -> dict[str, object]:
        counts = (
            get_notification_counts()
            if get_notification_counts is not None
            else NotificationCounts(0, 0, 0, 0)
        )
        return {
            "searches": stats.searches,
            "cache_hits": stats.cache_hits,
            "cache_misses": stats.cache_misses,
            "db_queries": get_db_queries() if get_db_queries is not None else 0,
            "notifications": {
                "queued": counts.queued,
                "completed": counts.completed,
                "rejected": counts.rejected,
                "in_flight": counts.in_flight,
            },
        }

    @app.get("/rooms/free")
    def get_free_rooms(
        check_in: date,
        check_out: date,
        limit: int = Query(default=20, ge=1, le=100),
        after: str | None = Query(default=None),
    ) -> dict[str, object]:
        stay = DateRange(check_in, check_out)
        if not stay.is_valid():
            raise HTTPException(status_code=400, detail="InvalidDates")

        stats.searches += 1
        if cache is not None:
            cached = cache.get(check_in, check_out)
            if cached is not None:
                stats.cache_hits += 1
                return _paginate_rooms(cached, limit, after)
            stats.cache_misses += 1

        free_rooms = sorted(service.find_free_rooms(stay), key=lambda r: r.number)
        room_dicts: list[dict[str, object]] = [
            {"number": room.number, "type": room.type, "nightly_rate": room.nightly_rate}
            for room in free_rooms
        ]
        if cache is not None:
            cache.set(check_in, check_out, room_dicts, ttl_seconds=30)

        return _paginate_rooms(room_dicts, limit, after)

    @app.post("/reservations", status_code=201)
    def create_reservation(
        body: ReserveRequest,
        idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    ) -> dict[str, str | None]:
        stay = DateRange(body.check_in, body.check_out)
        guest = Guest(body.guest_name, body.guest_email)
        result = service.reserve(guest, Room(body.room_number, ""), stay, idempotency_key=idempotency_key)
        if result.outcome == "InvalidDates":
            raise HTTPException(status_code=400, detail="InvalidDates")
        if result.outcome == "Unavailable":
            raise HTTPException(status_code=409, detail="Unavailable")
        if result.outcome == "IdempotencyConflict":
            raise HTTPException(status_code=422, detail="IdempotencyKeyReused")
        if result.outcome != "Accepted":
            raise HTTPException(status_code=400, detail=result.outcome)
        if cache is not None:
            cache.bump_version()
        return {"id": result.reservation_id, "status": "Confirmed"}

    @app.delete("/reservations/{reservation_id}", status_code=204)
    def cancel_reservation(reservation_id: str) -> Response:
        if not service.cancel(reservation_id):
            raise HTTPException(status_code=404, detail="NotFound")
        if cache is not None:
            cache.bump_version()
        return Response(status_code=204)

    return app
