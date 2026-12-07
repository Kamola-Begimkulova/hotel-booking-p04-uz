"""HTTP API qatlami (FastAPI): kesh, /stats, idempotency va ReadYourWrites routing bilan."""
from __future__ import annotations

from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import date
from pathlib import Path
import time
from typing import Callable

from fastapi import Cookie, FastAPI, Header, HTTPException, Query, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel

from hotel_booking.api_cache import AvailabilityCache
from hotel_booking.notifications import NotificationCounts
from hotel_booking.read_routing import read_routing_scope
from hotel_booking.reservations import BookingService, DateRange, Guest
from hotel_booking.rooms import Room
from hotel_booking.version_vector import ClashRecord, InMemoryClashStore, compare_vectors

READ_YOUR_WRITES_COOKIE = "read_your_writes"
READ_YOUR_WRITES_WINDOW_SECONDS = 5


class ReserveRequest(BaseModel):
    guest_name: str
    guest_email: str
    room_number: str
    check_in: date
    check_out: date


class SpecialRequestEdit(BaseModel):
    special_request: str
    vector: dict[str, int]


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


def _should_read_primary(cookie_value: str | None, now: float) -> bool:
    if not cookie_value:
        return False
    try:
        return now < float(cookie_value)
    except ValueError:
        return False


def create_app(
    service: BookingService,
    cache: AvailabilityCache | None = None,
    get_db_queries: Callable[[], int] | None = None,
    get_notification_counts: Callable[[], NotificationCounts] | None = None,
    on_shutdown: Callable[[], None] | None = None,
    openapi_path: Path | None = None,
    clock: Callable[[], float] = time.time,
    clash_store: InMemoryClashStore | None = None,
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        yield
        if on_shutdown is not None:
            on_shutdown()

    app = FastAPI(title="Mehmonxona bron qilish API", version="0.12.0", lifespan=lifespan)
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
        ryw_cookie: str | None = Cookie(default=None, alias=READ_YOUR_WRITES_COOKIE),
    ) -> dict[str, object]:
        stay = DateRange(check_in, check_out)
        if not stay.is_valid():
            raise HTTPException(status_code=400, detail="InvalidDates")

        stats.searches += 1
        use_primary = _should_read_primary(ryw_cookie, clock())
        if cache is not None and not use_primary:
            cached = cache.get(check_in, check_out)
            if cached is not None:
                stats.cache_hits += 1
                return _paginate_rooms(cached, limit, after)
            stats.cache_misses += 1

        with read_routing_scope(use_primary):
            free_rooms = sorted(service.find_free_rooms(stay), key=lambda r: r.number)
        room_dicts: list[dict[str, object]] = [
            {"number": room.number, "type": room.type, "nightly_rate": room.nightly_rate}
            for room in free_rooms
        ]
        if cache is not None and not use_primary:
            cache.set(check_in, check_out, room_dicts, ttl_seconds=30)

        return _paginate_rooms(room_dicts, limit, after)

    @app.post("/reservations", status_code=201)
    def create_reservation(
        response: Response,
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
        if result.outcome == "PaymentFailed":
            raise HTTPException(status_code=402, detail="PaymentFailed")
        if result.outcome != "Accepted":
            raise HTTPException(status_code=400, detail=result.outcome)
        if cache is not None:
            cache.bump_version()
        expires_at = clock() + READ_YOUR_WRITES_WINDOW_SECONDS
        response.set_cookie(
            key=READ_YOUR_WRITES_COOKIE,
            value=f"{expires_at:.3f}",
            max_age=READ_YOUR_WRITES_WINDOW_SECONDS,
            path="/",
        )
        return {"id": result.reservation_id, "status": "Confirmed"}

    @app.get("/reservations/{reservation_id}")
    def get_reservation(
        reservation_id: str,
        ryw_cookie: str | None = Cookie(default=None, alias=READ_YOUR_WRITES_COOKIE),
    ) -> dict[str, object]:
        use_primary = _should_read_primary(ryw_cookie, clock())
        with read_routing_scope(use_primary):
            reservation = service.get_reservation(reservation_id)
        if reservation is None:
            raise HTTPException(status_code=404, detail="NotFound")
        return {
            "id": reservation.id,
            "guest_name": reservation.guest.name,
            "guest_email": reservation.guest.email,
            "room_number": reservation.room.number,
            "check_in": reservation.stay.check_in.isoformat(),
            "check_out": reservation.stay.check_out.isoformat(),
            "status": reservation.status.value,
            "special_request": reservation.special_request,
            "version_vector": reservation.version_vector,
        }

    @app.patch("/reservations/{reservation_id}/request")
    def update_special_request(reservation_id: str, body: SpecialRequestEdit) -> dict[str, object]:
        with read_routing_scope(True):
            reservation = service.get_reservation(reservation_id)
        if reservation is None:
            raise HTTPException(status_code=404, detail="NotFound")

        relation = compare_vectors(body.vector, reservation.version_vector)
        if relation == "stale":
            raise HTTPException(status_code=409, detail="StaleEdit")
        if relation == "clash":
            if clash_store is not None:
                clash_store.record(
                    ClashRecord(
                        reservation_id=reservation.id,
                        incoming_request=body.special_request,
                        incoming_vector=dict(body.vector),
                        existing_request=reservation.special_request,
                        existing_vector=dict(reservation.version_vector),
                    )
                )
            raise HTTPException(status_code=409, detail="ConcurrentEditClash")

        reservation.special_request = body.special_request
        reservation.version_vector = dict(body.vector)
        service.store.save(reservation)
        return {
            "status": "accepted",
            "special_request": reservation.special_request,
            "version_vector": reservation.version_vector,
        }

    @app.delete("/reservations/{reservation_id}", status_code=204)
    def cancel_reservation(response: Response, reservation_id: str) -> Response:
        with read_routing_scope(True):
            cancelled = service.cancel(reservation_id)
        if not cancelled:
            raise HTTPException(status_code=404, detail="NotFound")
        if cache is not None:
            cache.bump_version()
        expires_at = clock() + READ_YOUR_WRITES_WINDOW_SECONDS
        response.set_cookie(
            key=READ_YOUR_WRITES_COOKIE,
            value=f"{expires_at:.3f}",
            max_age=READ_YOUR_WRITES_WINDOW_SECONDS,
            path="/",
        )
        response.status_code = 204
        return response

    return app
