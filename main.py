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


# Tämä moduuli vastaa HTTP-rajapinnasta (FastAPI-endpointit) ja virheiden
# muuntamisesta sopiviksi HTTP-statuksiksi. Varsinainen liiketoimintalogiikka
# ja in-memory-tallennus on kapseloitu services.py-tiedostoon.
app = FastAPI(title="Room Reservation API")


@app.post(
    "/rooms/{room_id}/reservations",
    response_model=Reservation,
    # responses määrittelee dokumentaatiossa millaisia virhetilanteita endpointista
    # voi tulla ulos. Varsinainen logiikka on services-kerroksessa, mutta tässä
    # tehdään domain-poikkeuksista HTTP-statuksia.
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

    Tässä endpointissa ei ole varsinaista liiketoimintalogiikkaa, vaan se välittää
    kutsun services-kerrokselle. Mahdolliset domain-poikkeukset muunnetaan
    tarkoituksenmukaisiksi HTTP-statuksiksi (400 / 409).
    """
    try:
        return create_reservation_for_room(room_id=room_id, payload=payload)
    except ReservationInPastError as exc:
        # Menneisyyteen tehty varaus on virheellinen syöte -> 400 Bad Request
        raise HTTPException(status_code=400, detail=str(exc))
    except ReservationOverlapError as exc:
        # Päällekkäinen varaus saman huoneen sisällä -> 409 Conflict
        raise HTTPException(status_code=409, detail=str(exc))


@app.delete(
    "/rooms/{room_id}/reservations/{reservation_id}",
    status_code=204,
    # 204 tarkoittaa, että poisto onnistui eikä vastausrunkoa palauteta.
    # Jos varaus puuttuu, palautetaan 404 Not Found.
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

    Endpoint huolehtii ainoastaan siitä, että domain-tasolla heitetty
    ReservationNotFoundError muunnetaan HTTP 404 -statukseksi.
    """
    try:
        delete_reservation_for_room(room_id=room_id, reservation_id=reservation_id)
    except ReservationNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.get(
    "/rooms/{room_id}/reservations",
    response_model=List[Reservation],
    # Palauttaa listan varauksista, joka voi olla myös tyhjä; tätä kuvataan
    # responses-määrittelyllä dokumentaatiossa.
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

    Tässä kerroksessa ei tehdä suodatuksia tai muuta logiikkaa, vaan välitetään
    pyyntö sellaisenaan services-kerrokselle.
    """
    return list_reservations_for_room(room_id=room_id)


@app.get("/")
def health() -> dict:
    """
    Yksinkertainen terveystarkistus-endpoint, jota voidaan käyttää esim.
    valvonta- tai käynnissäolotarkistuksiin.
    """
    return {"status": "ok"}


if __name__ == "__main__":
    # Mahdollistaa ajon: python main.py
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)


