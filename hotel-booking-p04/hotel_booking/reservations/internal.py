"""Reservations modulining ichki kodi: qulfli xotira va PostgreSQL omborlari (idempotency bilan)."""
from __future__ import annotations

import threading

import psycopg2

from hotel_booking.rooms import Room

from .domain import DateRange, Guest, IdempotencyConflict, OverlapRejected, Reservation, ReservationStatus


class InMemoryReservationStore:
    def __init__(self) -> None:
        self._rows: list[Reservation] = []
        self._idempotency: dict[str, tuple[str, str]] = {}  # key -> (request_hash, reservation_id)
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
            self._save_unlocked(reservation)

    def save_idempotent(self, reservation: Reservation, idempotency_key: str, request_hash: str) -> str:
        with self._lock:
            existing = self._idempotency.get(idempotency_key)
            if existing is not None:
                stored_hash, stored_id = existing
                if stored_hash != request_hash:
                    raise IdempotencyConflict("Idempotency-Key boshqa so'rov uchun qayta ishlatilgan")
                return stored_id

            self._save_unlocked(reservation)
            self._idempotency[idempotency_key] = (request_hash, reservation.id)
            return reservation.id

    def _save_unlocked(self, reservation: Reservation) -> None:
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
                    self._upsert_reservation(cur, reservation)
        except psycopg2.IntegrityError as error:
            if getattr(error, "pgcode", None) == "23P01":
                raise OverlapRejected("PostgreSQL exclusion constraint rad etdi") from error
            raise

    def save_idempotent(self, reservation: Reservation, idempotency_key: str, request_hash: str) -> str:
        conn = psycopg2.connect(self._dsn)
        try:
            with conn:
                with conn.cursor() as cur:
                    try:
                        cur.execute(
                            "INSERT INTO idempotency_keys (key, request_hash) VALUES (%s, %s)",
                            (idempotency_key, request_hash),
                        )
                    except psycopg2.IntegrityError as err:
                        if getattr(err, "pgcode", None) != "23505":
                            raise
                        conn.rollback()
                        with conn.cursor() as read_cur:
                            read_cur.execute(
                                "SELECT reservation_id, request_hash FROM idempotency_keys WHERE key = %s",
                                (idempotency_key,),
                            )
                            row = read_cur.fetchone()
                            if row is None:
                                raise
                            stored_id, stored_hash = row[0], row[1]
                            if stored_hash != request_hash:
                                raise IdempotencyConflict("Idempotency-Key boshqa so'rov uchun qayta ishlatilgan")
                            return str(stored_id)

                    try:
                        self._upsert_reservation(cur, reservation)
                    except psycopg2.IntegrityError as err:
                        if getattr(err, "pgcode", None) == "23P01":
                            raise OverlapRejected("PostgreSQL exclusion constraint rad etdi") from err
                        raise

                    cur.execute(
                        "UPDATE idempotency_keys SET reservation_id = %s WHERE key = %s",
                        (reservation.id, idempotency_key),
                    )
                    return reservation.id
        finally:
            conn.close()

    def _upsert_reservation(self, cur, reservation: Reservation) -> None:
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
