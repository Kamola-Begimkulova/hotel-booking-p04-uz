"""HTTP API qatlami (FastAPI): to'rtta moduldan tashqarida, faqat public shartnomalarga tayanadi."""
from __future__ import annotations

from datetime import date
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel

from hotel_booking.reservations import BookingService, DateRange, Guest
from hotel_booking.rooms import Room


class ReserveRequest(BaseModel):
    guest_name: str
    guest_email: str
    room_number: str
    check_in: date
    check_out: date


def create_app(service: BookingService, openapi_path: Path | None = None) -> FastAPI:
    app = FastAPI(title="Mehmonxona bron qilish API", version="0.7.0")
    spec_path = openapi_path or Path(__file__).resolve().parent.parent / "docs" / "openapi.yaml"

    @app.get("/openapi.yaml", include_in_schema=False)
    def get_openapi_yaml() -> FileResponse:
        if not spec_path.exists():
            raise HTTPException(status_code=404, detail="openapi.yaml topilmadi")
        return FileResponse(spec_path, media_type="application/yaml")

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

        free_rooms = sorted(service.find_free_rooms(stay), key=lambda r: r.number)
        if after is not None:
            free_rooms = [room for room in free_rooms if room.number > after]

        page = free_rooms[:limit]
        next_after = page[-1].number if len(free_rooms) > limit and page else None
        return {
            "rooms": [
                {"number": room.number, "type": room.type, "nightly_rate": room.nightly_rate}
                for room in page
            ],
            "next_after": next_after,
        }

    @app.post("/reservations", status_code=201)
    def create_reservation(body: ReserveRequest) -> dict[str, str | None]:
        stay = DateRange(body.check_in, body.check_out)
        guest = Guest(body.guest_name, body.guest_email)
        result = service.reserve(guest, Room(body.room_number, ""), stay)
        if result.outcome == "InvalidDates":
            raise HTTPException(status_code=400, detail="InvalidDates")
        if result.outcome == "Unavailable":
            raise HTTPException(status_code=409, detail="Unavailable")
        if result.outcome != "Accepted":
            raise HTTPException(status_code=400, detail=result.outcome)
        return {"id": result.reservation_id, "status": "Confirmed"}

    @app.delete("/reservations/{reservation_id}", status_code=204)
    def cancel_reservation(reservation_id: str) -> Response:
        if not service.cancel(reservation_id):
            raise HTTPException(status_code=404, detail="NotFound")
        return Response(status_code=204)

    return app
