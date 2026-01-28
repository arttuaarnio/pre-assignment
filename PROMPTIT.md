# Prompti 1 (Vaihe 1)

Olet senior-tasoinen ohjelmistokehittäjä ja tehtävänäsi on toteuttaa yksinkertaisen, mutta toimiva REST-API.
Tavoitteena EI ole täydellinen arkkitehtuuri, vaan selkeä ja ajettava perusratkaisu.

Toteuta kokoushuoneiden varausrajapinta (API) seuraavilla vaatimuksilla:

Toiminnallisuus
- Käyttäjä voi luoda varauksen huoneelle tietylle aikavälille
- Käyttäjä voi peruuttaa (poistaa) varauksen
- Käyttäjä voi listata kaikki tietyn huoneen varaukset

Business-logiikka
- Varaukset eivät saa mennä päällekkäin saman huoneen sisällä
- Varaus ei saa sijoittua menneisyyteen
- Aloitusajan täytyy olla ennen lopetusaikaa

Tekniset rajoitteet
- Käytä Pythonia ja FastAPI:a
- Käytä in-memory tallennusta (dict), älä tietokantaa
- Älä lisää autentikointia tai käyttäjähallintaa
- Pidä ratkaisu mahdollisimman yksinkertaisena

Rakenne
- Sovelluksen tulee olla ajettavissa suoraan (esim. `uvicorn`)
- Helposti ymmärrettävä

Muuta
- Lisää tarvittaessa kommentteja selittämään logiikkaa
- Virheenkäsittely saa olla perustasolla (esim. HTTP 400/404)
- Älä optimoi liikaa tai rakenna “ylisuunniteltua” ratkaisua

Lopputuloksen tulee olla:
- Ajettava FastAPI-sovellus
- Täyttää kaikki perusvaatimukset
- Riittävän yksinkertainen

Tuota tarvittavat tiedostot ja lähdekoodi.

## Vastaus

Yhteenveto

Olen toteuttanut sinulle ajettavan FastAPI-sovelluksen, joka täyttää pyytämäsi vaatimukset:
- Tiedostot
    - main.py: sisältää koko REST-API:n:
        - POST /rooms/{room_id}/reservations: luo varauksen (generoitu id, room_id, start_time, end_time)
            - Tarkistaa:
                - ei menneisyyteen (start_time > nykyhetki)
                - ei päällekkäisiä varauksia saman huoneen sisällä (puoliavoimet aikavälit [start,end)
                - start_time < end_time (validoitu Pydanticin field_validator-tarkistuksella)
            - DELETE /rooms/{room_id}/reservations/{reservation_id}: peruuttaa varauksen (404 jos ei löydy)
            - GET /rooms/{room_id}/reservations: listaa huoneen varaukset
            - GET /: yksinkertainen health-check
            - In-memory-tallennus: reservations_by_room: Dict[str, List[Reservation]] + yksinkertainen juokseva next_reservation_id.
            - Suora ajo mahdollista komennolla python main.py (käyttää uvicornia sisäisesti).

- requirements.txt: FastAPI, uvicorn ja Pydantic määriteltyinä asennusta varten.
- README.md: lyhyet käyttöohjeet (virtuaaliympäristö, asennus, ajaminen, pää-endpointit ja liiketoimintasäännöt).

Voit nyt asentaa riippuvuudet pip install -r requirements.txt ja käynnistää palvelun joko python main.py tai uvicorn main:app --reload, ja testata rajapintaa esim. Swaggerin kautta osoitteessa http://localhost:8000/docs.

# Prompti 2 (Vaihe 1)
Haluan myös asennusohjeet UNIX-pohjaisille järjestelmille eli macOS/Linux

## Vastaus
Lisään README:hen erillisen macOS/Linux-asennusosion, jossa on selkeät komennot virtuaaliympäristön luontiin, riippuvuuksien asennukseen ja sovelluksen ajamiseen. Pidän ohjeet mahdollisimman suoraviivaisina.

macOS / Linux -asennusohjeet

Olen päivittänyt README.md-tiedoston ja lisännyt erillisen "Asennus (macOS / Linux)" -osion. Käytännön asennus menee nyt näin:

 1) Siirry projektikansiooncd /Users/arttuaarnio/developer/pre-assignment-arttu-aarnio
 2) Luo virtuaaliympäristöpython3 -m venv .venv
 3) Aktivoi virtuaaliympäristösource .venv/bin/activate
 4) Asenna riippuvuudetpip install --upgrade pippip install -r requirements.txt
 5) Käynnistä sovelluspython main.py tai uvicorn main:app --reload

Swagger-dokumentaatio löytyy kuten aiemmin osoitteesta http://localhost:8000/docs.

# Prompti 3 (Vaihe 1)

Huoneen varaaminen ei onnistunut, saimme tällaisen virheilmoituksen:

TypeError: can't compare offset-naive and offset-aware datetimes
INFO:     127.0.0.1:57347 - "GET /rooms/0/reservations HTTP/1.1" 200 OK
INFO:     127.0.0.1:57349 - "GET /rooms/0/reservations HTTP/1.1" 200 OK
INFO:     127.0.0.1:57355 - "POST /rooms/neukkari/reservations HTTP/1.1" 500 Internal Server Error
ERROR:    Exception in ASGI application

## Vastaus

Teen pienen korjauksen aikavyöhykekäsittelyyn main.py:ssa (muutan nykyhetken ja varausajat aina timezone-tietoisiksi UTC-ajaksi), jotta offset-naive vs offset-aware -vertailu ei enää kaadu.

Mistä virhe johtuu?
Pydantic/FastAPI parsii requestin start_time/end_time-kentät joskus aikavyöhyke-tietoisina (+02:00 tms.), kun taas koodissa käytettiin datetime.utcnow() (offset-naive), ja Python ei salli vertailla näitä keskenään → TypeError: can't compare offset-naive and offset-aware datetimes.

Mitä korjasin?

Päivitin main.py-tiedostoa näin:

- get_now_utc() palauttaa nyt timezone-tietoisen UTC-ajan:

```bash
from datetime import datetime, timezonedef get_now_utc() -> datetime:    return datetime.now(timezone.utc)
```

- Lisäsin apufunktion, joka normalisoi kaikki ajat UTC:hen:

```bash
def ensure_utc(dt: datetime) -> datetime:    if dt.tzinfo is None:        return dt.replace(tzinfo=timezone.utc)    return dt.astimezone(timezone.utc)
```

- create_reservation-endpointissa kaikki vertailut ja tallennus tehdään nyt UTC-aikoina:

```bash
now = get_now_utc()
start_utc = ensure_utc(payload.start_time)
end_utc = ensure_utc(payload.end_time)

if start_utc <= now:
    raise HTTPException(status_code=400, detail="Reservation cannot start in the past")

# päällekkäisyystarkistus'

existing_start_utc = ensure_utc(existing.start_time)
existing_end_utc = ensure_utc(existing.end_time)
if reservations_overlap(start_utc, end_utc, existing_start_utc, existing_end_utc):    
    ...

# tallennus

reservation = Reservation(
        id=next_reservation_id,
        room_id=room_id,    
        start_time=start_utc,    
        end_time=end_utc,
        )
```
Miten jatkaa?
1. Pysäytä käynnissä oleva palvelin (Ctrl+C).

2. Käynnistä se uudelleen

3. Kokeile samaa huoneen varausta uudelleen (esim. Swaggerin POST /rooms/{room_id}/reservations kautta).

Nyt varauksen pitäisi mennä läpi (tai antaa vain odotettuja business-virheitä, ei enää TypeError-poikkeusta).

# Prompti 4 (Vaihe 2)
Haluan, että business-logiikka refaktoroidaan näiden ohjeiden mukaisesti:

1. Kaikki business-logiikka liittyen varauksen luontiin, listaukseen ja poistoon siirretään uuteen tiedostoon services.py.
   - Liiketoimintalogiikka sisältää:
     * Varausten päällekkäisyyksien tarkistamisen
     * Määräaikojen validoinnin (alkuaika ennen loppua, ei menneisyyteen)
     * ID:n generoinnin
     * Tallennuksen muistissa
   - services.py:n funktiot:
     * create_reservation_for_room(room_id: str, payload: ReservationCreate) -> Reservation
     * list_reservations_for_room(room_id: str) -> List[Reservation]
     * delete_reservation_for_room(room_id: str, reservation_id: int) -> None

2. main.py säilyy endpointtien ja FastAPI-appin tiedostona:
   - POST /rooms/{room_id}/reservations kutsuu create_reservation_for_room
   - GET /rooms/{room_id}/reservations kutsuu list_reservations_for_room
   - DELETE /rooms/{room_id}/reservations/{reservation_id} kutsuu delete_reservation_for_room
   - main.py:ssä ei ole enää liiketoimintalogiikkaa, vain endpointit ja rajapintatasolla käsitellään HTTPExceptionit

3. Älä muuta tiedostojen nimeämisiä, in-memory-tallennusta tai malleja vaan keskity liiketoimintalogiikan siirtoon service.py-tiedostoon.

Tee valmis refaktoroitu koodi **services.py** ja **päivitetty main.py**, niin että kaikki toimii samalla tavalla kuin alkuperäisessä main.py:ssä.

## Vastaus

Aion siirtää kaiken varauslogiikan uuteen services.py-tiedostoon (mallit, in-memory-tallennus, validaatiot) ja yksinkertaistaa main.py kutsumaan näitä funktioita ja kääntämään domain-virheet HTTP-statuksiksi.

Mitä tein
Olen nyt refaktoroinut koodin ohjeidesi mukaisesti kahteen kerrokseen: services.py (business-logiikka) ja päivitetty main.py (HTTP-rajapinta).

services.py – kaikki liiketoimintalogiikka

Uusi services.py sisältää:

- Mallit (samalla rakenteella kuin ennen):
    - ReservationCreate
    - Reservation (perii ReservationCreate, lisää id ja room_id)
    - ErrorResponse

- In-memory-tallennus ja ID-generaattori:
    - reservations_by_room: Dict[str, List[Reservation]]
    - next_reservation_id: int
- Aika- ja päällekkäisyyslogiikka:
    - get_now_utc() – timezone-tietoinen UTC-aika
    - ensure_utc(dt) – normalisoi kaikki ajat UTC:hen
    - reservations_overlap(...) – tarkistaa päällekkäisyyden
- Domain-poikkeukset (ei HTTP-riippuvuutta):
    - ReservationInPastError
    - ReservationOverlapError
    - ReservationNotFoundError
- Pyydetyt palvelufunktiot:
    - create_reservation_for_room(room_id: str, payload: ReservationCreate) -> Reservation
        - Validoi ettei alku ole menneisyydessä
        - Validoi päällekkäisyydet
        - Generoi ID:n ja tallentaa reservations_by_room-rakenteeseen
    - list_reservations_for_room(room_id: str) -> List[Reservation]
        - Palauttaa huoneen varaukset (tai tyhjän listan)
    - delete_reservation_for_room(room_id: str, reservation_id: int) -> None
        - Poistaa varauksen tai heittää ReservationNotFoundError

Päivitetty main.py – vain endpointit ja HTTPExceptionit

main.py on nyt puhdas rajapintakerros:
- Importit:

```bash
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
    list_reservations_for_room,)

```
- app ja endpointit (business-logiikka siirretty pois)
1. POST /rooms/{room_id}/reservations
    - Kutsuu create_reservation_for_room
    - Kääntää domain-poikkeukset HTTP-virheiksi:
```bash
try:
    return create_reservation_for_room(room_id=room_id, payload=payload)
except ReservationInPastError as exc:
    raise HTTPException(status_code=400, detail=str(exc))
except ReservationOverlapError as exc:
    raise HTTPException(status_code=400, detail=str(exc))
```
2. DELETE /rooms/{room_id}/reservations/{reservation_id}
- Kutsuu delete_reservation_for_room
- Mapppaa ReservationNotFoundError → 404:
```bash
try:
    delete_reservation_for_room(room_id=room_id, reservation_id=reservation_id)
except ReservationNotFoundError as exc:
    raise HTTPException(status_code=404, detail=str(exc))
```

3. GET /rooms/{room_id}/reservations
- Kutsuu suoraan list_reservations_for_room:
```bash
return list_reservations_for_room(room_id=room_id)
```
4. Health-check ja ```if __name__ == "__main__" ```-osio ovat ennallaan.

# Prompti 5 (vaihe 2)

Seuraavaksi haluan parannella API-endpointteja siten, että:

- Varausten päällekkäisyydet palauttavat HTTP 409 Conflict.
- Menneisyyteen tehtävät varaukset palauttavat HTTP 400 Bad Request.
- Varausta ei löytyessä palautetaan edelleen HTTP 404 Not Found.
- Lisää kaikkiin endpointteihin selkeät responses-määrittelyt.
- Säilytä nykyinen modulaarinen rakenne: services.py liiketoimintalogiikalle, main.py FastAPI-endpointeille.
- Älä muuta muita funktioita kuin virheenkäsittely ja palautettavat HTTP-koodit.

## Vastaus

Päivitetty main.py

```bash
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
```

