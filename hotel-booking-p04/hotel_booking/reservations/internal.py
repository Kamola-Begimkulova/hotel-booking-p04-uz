"""Reservations modulining ichki kodi: qulfli xotira va PostgreSQL omborlari."""
from __future__ import annotations

import threading

import psycopg2

from hotel_booking.rooms import Room

from .domain import DateRange, Guest, OverlapRejected, Reservation, ReservationStatus


class InMemoryReservationStore:
    def __init__(self) -> None:
        self._rows: list[Reservation] = []
        self._lock = threading.Lock()
        self._next_id = 101

    def next_reservation_id(self) -> str:
        with self._lock:
            res_id = f"R{self._next_id}"
            self._next_id += 1
            return res_id

    def count(self) -> int:
        with self._lock:
            return len(self._rows)

    def has_overlap(self, room: Room, stay: DateRange) -> bool:
        with self._lock:
            return any(row.blocks(room, stay) for row in self._rows)

    def save(self, reservation: Reservation) -> None:
        with self._lock:
            for index, row in enumerate(self._rows):
                if row.id == reservation.id:
                    self._rows[index] = reservation
                    return
            if reservation.status == ReservationStatus.CONFIRMED:
                if any(row.blocks(reservation.room, reservation.stay) for row in self._rows):
                    raise OverlapRejected("Xona bu kechalar uchun allaqachon band")
            self._rows.append(reservation)

    def find(self, reservation_id: str) -> Reservation | None:
        with self._lock:
            return next((row for row in self._rows if row.id == reservation_id), None)

    def count_confirmed(self, room: Room, stay: DateRange) -> int:
        with self._lock:
            return sum(1 for row in self._rows if row.blocks(room, stay))


class PostgresReservationStore:
    def __init__(self, dsn: str) -> None:
        self._dsn = dsn

    def next_reservation_id(self) -> str:
        with psycopg2.connect(self._dsn) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT nextval('reservation_id_seq')")
                return f"R{int(cur.fetchone()[0])}"

    def count(self) -> int:
        with psycopg2.connect(self._dsn) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) FROM reservations")
                return int(cur.fetchone()[0])

    def has_overlap(self, room: Room, stay: DateRange) -> bool:
        with psycopg2.connect(self._dsn) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT EXISTS ("
                    "  SELECT 1 FROM reservations "
                    "  WHERE room_number = %s AND status = 'Confirmed' "
                    "    AND check_in < %s AND %s < check_out"
                    ")",
                    (room.number, stay.check_out, stay.check_in),
                )
                return bool(cur.fetchone()[0])

    def save(self, reservation: Reservation) -> None:
        try:
            with psycopg2.connect(self._dsn) as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "INSERT INTO reservations (id, guest_name, guest_email, room_number, check_in, check_out, status) "
                        "VALUES (%s, %s, %s, %s, %s, %s, %s) "
                        "ON CONFLICT (id) DO UPDATE SET status = EXCLUDED.status",
                        (
                            reservation.id,
                            reservation.guest.name,
                            reservation.guest.email,
                            reservation.room.number,
                            reservation.stay.check_in,
                            reservation.stay.check_out,
                            reservation.status.value,
                        ),
                    )
        except psycopg2.IntegrityError as error:
            if getattr(error, "pgcode", None) == "23P01":
                raise OverlapRejected("PostgreSQL exclusion constraint rad etdi") from error
            raise

    def find(self, reservation_id: str) -> Reservation | None:
        with psycopg2.connect(self._dsn) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT r.id, r.guest_name, r.guest_email, rm.number, rm.room_type, rm.nightly_rate, rm.in_service, "
                    "       r.check_in, r.check_out, r.status "
                    "FROM reservations r JOIN rooms rm ON rm.number = r.room_number "
                    "WHERE r.id = %s",
                    (reservation_id,),
                )
                row = cur.fetchone()
                if row is None:
                    return None
                room = Room(number=row[3], type=row[4], nightly_rate=row[5], in_service=row[6])
                res = Reservation(row[0], Guest(row[1], row[2]), room, DateRange(row[7], row[8]))
                res.status = ReservationStatus(row[9])
                return res

    def count_confirmed(self, room: Room, stay: DateRange) -> int:
        with psycopg2.connect(self._dsn) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT COUNT(*) FROM reservations "
                    "WHERE room_number = %s AND status = 'Confirmed' "
                    "  AND check_in < %s AND %s < check_out",
                    (room.number, stay.check_out, stay.check_in),
                )
                return int(cur.fetchone()[0])
