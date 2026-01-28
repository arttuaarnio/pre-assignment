from typing import List

from fastapi import FastAPI, HTTPException, Path

from services import (
    ErrorResponse,
    Reservation,
    ReservationCreate,
    ReservationInPastError,
    ReservationNotFoundError,
    ReservationOverlapError,
    create_reservation_for_room,
    delete_reservation_for_room,
    list_reservations_for_room,
)


app = FastAPI(title="Room Reservation API")


@app.post(
    "/rooms/{room_id}/reservations",
    response_model=Reservation,
    responses={
        400: {
            "model": ErrorResponse,
            "description": "Invalid reservation (e.g. starts in the past or fails validation).",
        },
        409: {
            "model": ErrorResponse,
            "description": "Reservation overlaps with an existing reservation.",
        },
    },
)
def create_reservation(
    room_id: str = Path(..., description="Huoneen tunniste"),
    payload: ReservationCreate = ...,
) -> Reservation:
    """
    Luo uuden varauksen annetulle huoneelle.
    Varsinainen liiketoimintalogiikka on services.create_reservation_for_room-funktiossa.
    """
    try:
        return create_reservation_for_room(room_id=room_id, payload=payload)
    except ReservationInPastError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except ReservationOverlapError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@app.delete(
    "/rooms/{room_id}/reservations/{reservation_id}",
    status_code=204,
    responses={
        404: {
            "model": ErrorResponse,
            "description": "Reservation not found for the given room and id.",
        },
    },
)
def delete_reservation(
    room_id: str = Path(..., description="Huoneen tunniste"),
    reservation_id: int = Path(..., description="Varauksen tunniste"),
) -> None:
    """
    Poistaa varauksen annetusta huoneesta.
    Varsinainen liiketoimintalogiikka on services.delete_reservation_for_room-funktiossa.
    """
    try:
        delete_reservation_for_room(room_id=room_id, reservation_id=reservation_id)
    except ReservationNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.get(
    "/rooms/{room_id}/reservations",
    response_model=List[Reservation],
    responses={
        200: {
            "description": "List of reservations for the given room (can be empty).",
        },
    },
)
def list_reservations(
    room_id: str = Path(..., description="Huoneen tunniste"),
) -> List[Reservation]:
    """
    Listaa kaikki annetun huoneen varaukset.
    Varsinainen liiketoimintalogiikka on services.list_reservations_for_room-funktiossa.
    """
    return list_reservations_for_room(room_id=room_id)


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


