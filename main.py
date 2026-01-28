from datetime import datetime, timezone
from typing import Dict, List, Optional

from fastapi import FastAPI, HTTPException, Path
from pydantic import BaseModel, field_validator


app = FastAPI(title="Room Reservation API")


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


# In-memory -tallennus:
# - avain: room_id (str)
# - arvo: list[Reservation]
reservations_by_room: Dict[str, List[Reservation]] = {}

# Yksinkertainen juokseva id-generaattori
next_reservation_id: int = 1


def get_now_utc() -> datetime:
    """
    Palautetaan nykyhetki UTC-ajassa.
    FastAPI/Pydantic parsii oletuksena ISO8601-aikaleimat.
    """
    # Palautetaan timezone-tietoinen UTC-datetime.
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


@app.post(
    "/rooms/{room_id}/reservations",
    response_model=Reservation,
    responses={
        400: {"model": ErrorResponse},
    },
)
def create_reservation(
    room_id: str = Path(..., description="Huoneen tunniste"),
    payload: ReservationCreate = ...,
) -> Reservation:
    """
    Luo uuden varauksen annetulle huoneelle.

    Liiketoimintasäännöt:
    - Varaus ei saa olla menneisyydessä (alkuaika > nyt).
    - Ei päällekkäisyyksiä saman huoneen varausten kanssa.
    """
    global next_reservation_id

    # Normalisoidaan ajat UTC:hen, jotta vältytään offset-naive/aware -vertailuilta.
    now = get_now_utc()
    start_utc = ensure_utc(payload.start_time)
    end_utc = ensure_utc(payload.end_time)

    if start_utc <= now:
        # Menneisyyteen ei saa varata (alkuhetken pitää olla tulevaisuudessa)
        raise HTTPException(status_code=400, detail="Reservation cannot start in the past")

    room_reservations = reservations_by_room.setdefault(room_id, [])

    # Tarkistetaan päällekkäisyydet
    for existing in room_reservations:
        existing_start_utc = ensure_utc(existing.start_time)
        existing_end_utc = ensure_utc(existing.end_time)
        if reservations_overlap(start_utc, end_utc, existing_start_utc, existing_end_utc):
            raise HTTPException(
                status_code=400,
                detail="Reservation overlaps with an existing reservation",
            )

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


@app.delete(
    "/rooms/{room_id}/reservations/{reservation_id}",
    status_code=204,
    responses={
        404: {"model": ErrorResponse},
    },
)
def delete_reservation(
    room_id: str = Path(..., description="Huoneen tunniste"),
    reservation_id: int = Path(..., description="Varauksen tunniste"),
) -> None:
    """
    Poistaa varauksen annetusta huoneesta.
    Jos varausta ei löydy, palautetaan 404.
    """
    room_reservations = reservations_by_room.get(room_id)
    if not room_reservations:
        raise HTTPException(status_code=404, detail="Reservation not found")

    # Etsitään ja poistetaan oikea varaus
    for idx, res in enumerate(room_reservations):
        if res.id == reservation_id:
            room_reservations.pop(idx)
            # Jos lista tyhjenee, voidaan halutessa poistaa huone avaimista
            if not room_reservations:
                reservations_by_room.pop(room_id, None)
            return

    raise HTTPException(status_code=404, detail="Reservation not found")


@app.get(
    "/rooms/{room_id}/reservations",
    response_model=List[Reservation],
)
def list_reservations(
    room_id: str = Path(..., description="Huoneen tunniste"),
) -> List[Reservation]:
    """
    Listaa kaikki annetun huoneen varaukset.
    """
    return reservations_by_room.get(room_id, [])


@app.get("/")
def health() -> dict:
    """
    Yksinkertainen terveystarkistus.
    """
    return {"status": "ok"}


if __name__ == "__main__":
    # Mahdollistaa ajon: python main.py
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)


