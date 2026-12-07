"""Rooms modulining ichki kodi (internal): xotira va PostgreSQL kataloglari."""
from __future__ import annotations

import psycopg2

from .catalog import Room, RoomInfo


class InMemoryRoomCatalog:
    def __init__(self, rooms: list[Room]) -> None:
        self._rooms = list(rooms)
        self._by_number = {room.number: room for room in self._rooms}

    def all_rooms(self) -> list[Room]:
        return [room for room in self._rooms if room.in_service]

    def check(self, room_number: str) -> RoomInfo:
        room = self._by_number.get(room_number)
        if room is None:
            return RoomInfo(exists=False, in_service=False)
        return RoomInfo(
            exists=True,
            in_service=room.in_service,
            room_type=room.type,
            nightly_rate=room.nightly_rate,
        )


class PostgresRoomCatalog:
    def __init__(self, dsn: str) -> None:
        self._dsn = dsn

    def all_rooms(self) -> list[Room]:
        with psycopg2.connect(self._dsn) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT number, room_type, nightly_rate, in_service "
                    "FROM rooms WHERE in_service = TRUE ORDER BY number"
                )
                return [
                    Room(number=row[0], type=row[1], nightly_rate=row[2], in_service=row[3])
                    for row in cur.fetchall()
                ]

    def check(self, room_number: str) -> RoomInfo:
        with psycopg2.connect(self._dsn) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT room_type, nightly_rate, in_service FROM rooms WHERE number = %s",
                    (room_number,),
                )
                row = cur.fetchone()
                if row is None:
                    return RoomInfo(exists=False, in_service=False)
                return RoomInfo(exists=True, in_service=row[2], room_type=row[0], nightly_rate=row[1])
