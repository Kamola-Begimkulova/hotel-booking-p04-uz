"""Rooms moduli: xona ma'lumotlari va katalog shartnomasi (public contract)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Room:
    number: str
    type: str
    nightly_rate: int = 100
    in_service: bool = True


@dataclass(frozen=True)
class RoomInfo:
    exists: bool
    in_service: bool
    room_type: str = ""
    nightly_rate: int = 0


class RoomCatalog(Protocol):
    def all_rooms(self) -> list[Room]: ...
    def check(self, room_number: str) -> RoomInfo: ...
