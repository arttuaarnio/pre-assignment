# Prompti 1 (Cursor)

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

# Prompti 2 (Cursor)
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

# Prompti 3 (Cursor)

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