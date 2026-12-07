"""Rooms modulining ichki kodi (internal)."""
from __future__ import annotations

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
