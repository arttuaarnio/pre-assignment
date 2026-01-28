from datetime import datetime, timezone
from typing import List

from pydantic import BaseModel, field_validator

from storage import store

class ReservationCreate(BaseModel):
    """
    Malli uuden varauksen luontia varten.
    Käyttäjä antaa vain alku- ja loppuajan.
    """
    start_time: datetime
    end_time: datetime

    @field_validator("end_time")
    @classmethod
    def end_must_be_after_start(cls, v: datetime, info) -> datetime:
        """
        Varmistetaan, että loppuaika on aloitusaikaa myöhemmin.
        """
        start = info.data.get("start_time")
        if start is not None and v <= start:
            raise ValueError("end_time must be after start_time")
        return v


class Reservation(ReservationCreate):
    """
    Varaus, jolla on palvelun generoima tunniste.
    """
    id: int
    room_id: str


class ErrorResponse(BaseModel):
    detail: str



class ReservationInPastError(Exception):
    """Heitetään, kun varauksen alkuaika on menneisyydessä."""


class ReservationOverlapError(Exception):
    """Heitetään, kun varaus menee päällekkäin olemassa olevan varauksen kanssa."""


class ReservationNotFoundError(Exception):
    """Heitetään, kun pyydettyä varausta ei löydy."""


def get_now_utc() -> datetime:
    """Palautetaan nykyhetki timezone-tietoisena UTC-ajassa."""
    return datetime.now(timezone.utc)


def ensure_utc(dt: datetime) -> datetime:
    """
    Varmistaa, että datetime on timezone-tietoinen ja UTC-ajassa.
    """
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def reservations_overlap(a_start: datetime, a_end: datetime, b_start: datetime, b_end: datetime) -> bool:
    """
    Tarkistaa, menevätkö aikavälit [a_start, a_end) ja [b_start, b_end) päällekkäin.
    """
    return a_start < b_end and b_start < a_end



def create_reservation_for_room(room_id: str, payload: ReservationCreate) -> Reservation:
    """
    Luo uuden varauksen huoneelle.
    """
    now = get_now_utc()
    start_utc = ensure_utc(payload.start_time)
    end_utc = ensure_utc(payload.end_time)

    if start_utc <= now:
        raise ReservationInPastError("Reservation cannot start in the past")

    room_reservations: List[Reservation] = store.by_room.setdefault(room_id, [])

    # Tarkistetaan päällekkäisyydet
    for existing in room_reservations:
        if reservations_overlap(start_utc, end_utc, ensure_utc(existing.start_time), ensure_utc(existing.end_time)):
            raise ReservationOverlapError("Reservation overlaps with an existing reservation")

    # Luodaan ja tallennetaan varaus
    reservation = Reservation(
        id=store.next_id,
        room_id=room_id,
        start_time=start_utc,
        end_time=end_utc,
    )
    store.next_id += 1
    room_reservations.append(reservation)

    return reservation


def list_reservations_for_room(room_id: str) -> List[Reservation]:
    """Listaa kaikki annetun huoneen varaukset."""
    return store.by_room.get(room_id, [])


def delete_reservation_for_room(room_id: str, reservation_id: int) -> None:
    """
    Poistaa varauksen annetusta huoneesta.
    """
    room_reservations: List[Reservation] = store.by_room.get(room_id)
    if not room_reservations:
        raise ReservationNotFoundError("Reservation not found")

    for idx, res in enumerate(room_reservations):
        if res.id == reservation_id:
            room_reservations.pop(idx)
            if not room_reservations:
                store.by_room.pop(room_id, None)
            return

    raise ReservationNotFoundError("Reservation not found")
