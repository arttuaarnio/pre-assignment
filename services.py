from datetime import datetime, timezone
from typing import Dict, List

from pydantic import BaseModel, field_validator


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


# In-memory -tallennus:
# - avain: room_id (str)
# - arvo: list[Reservation]
reservations_by_room: Dict[str, List[Reservation]] = {}

# Yksinkertainen juokseva id-generaattori
next_reservation_id: int = 1


def get_now_utc() -> datetime:
    """
    Palautetaan nykyhetki timezone-tietoisena UTC-ajassa.
    """
    return datetime.now(timezone.utc)


def ensure_utc(dt: datetime) -> datetime:
    """
    Varmistetaan, että datetime on timezone-tietoinen ja UTC-ajassa.
    - Jos aikaleima on jo timezone-tietoinen, muutetaan se UTC:hen.
    - Jos aikaleima on "naive" (ei tzinfoa), tulkitaan se UTC:ksi.
    """
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def reservations_overlap(a_start: datetime, a_end: datetime, b_start: datetime, b_end: datetime) -> bool:
    """
    Tarkistaa, menevätkö aikavälit [a_start, a_end) ja [b_start, b_end) päällekkäin.
    Puoliavoin väli: loppuhetki ei ole enää varauksen piirissä.
    """
    return a_start < b_end and b_start < a_end


def create_reservation_for_room(room_id: str, payload: ReservationCreate) -> Reservation:
    """
    Luodaan uusi varaus annetulle huoneelle.

    Liiketoimintasäännöt:
    - Varaus ei saa olla menneisyydessä (alkuaika > nyt).
    - Ei päällekkäisyyksiä saman huoneen varausten kanssa.
    - ID generoidaan juoksevana in-memory -laskurista.
    """
    global next_reservation_id

    now = get_now_utc()
    start_utc = ensure_utc(payload.start_time)
    end_utc = ensure_utc(payload.end_time)

    if start_utc <= now:
        # Menneisyyteen ei saa varata (alkuhetken pitää olla tulevaisuudessa)
        raise ReservationInPastError("Reservation cannot start in the past")

    room_reservations = reservations_by_room.setdefault(room_id, [])

    # Tarkistetaan päällekkäisyydet
    for existing in room_reservations:
        existing_start_utc = ensure_utc(existing.start_time)
        existing_end_utc = ensure_utc(existing.end_time)
        if reservations_overlap(start_utc, end_utc, existing_start_utc, existing_end_utc):
            raise ReservationOverlapError("Reservation overlaps with an existing reservation")

    # Luodaan ja tallennetaan varaus
    reservation = Reservation(
        id=next_reservation_id,
        room_id=room_id,
        start_time=start_utc,
        end_time=end_utc,
    )
    next_reservation_id += 1
    room_reservations.append(reservation)

    return reservation


def list_reservations_for_room(room_id: str) -> List[Reservation]:
    """
    Listaa kaikki annetun huoneen varaukset.
    """
    return reservations_by_room.get(room_id, [])


def delete_reservation_for_room(room_id: str, reservation_id: int) -> None:
    """
    Poistaa varauksen annetusta huoneesta.
    Jos varausta ei löydy, heitetään ReservationNotFoundError.
    """
    room_reservations = reservations_by_room.get(room_id)
    if not room_reservations:
        raise ReservationNotFoundError("Reservation not found")

    # Etsitään ja poistetaan oikea varaus
    for idx, res in enumerate(room_reservations):
        if res.id == reservation_id:
            room_reservations.pop(idx)
            # Jos lista tyhjenee, voidaan halutessa poistaa huone avaimista
            if not room_reservations:
                reservations_by_room.pop(room_id, None)
            return

    raise ReservationNotFoundError("Reservation not found")


