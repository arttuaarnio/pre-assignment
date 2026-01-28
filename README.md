## Room Reservation API

Yksinkertainen kokoushuoneiden varausrajapinta FastAPI:lla.  
Toteutus käyttää in-memory-tallennusta (ei tietokantaa) ja on tarkoitettu
helposti ymmärrettäväksi lähtökohdaksi jatkokehitykselle.

### Asennus (macOS / Linux)

Vaatimukset:

- **Python 3.10+** (tarkista komennolla `python3 --version` tai `python --version`)
- **pip**-paketinhallinta

Asenna projekti esim. näin:

```bash
# Siirry projektikansioon
cd /Users/arttuaarnio/developer/pre-assignment-arttu-aarnio

# Luo virtuaaliympäristö (suositeltu)
python3 -m venv .venv

# Aktivoi virtuaaliympäristö
source .venv/bin/activate

# Asenna riippuvuudet
pip install --upgrade pip
pip install -r requirements.txt
```

### Asennus (Windows, PowerShell)

```bash
cd C:\polku\pre-assignment-arttu-aarnio
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Sovelluksen ajaminen

Voit ajaa sovelluksen joko suoraan Pythonilla:

```bash
python main.py
```

tai käyttäen uvicornia:

```bash
uvicorn main:app --reload
```

Oletuksena palvelu kuuntelee portissa `8000`:

- Perushealth-check: `GET http://localhost:8000/`
- Swagger UI: `GET http://localhost:8000/docs`

### Rajapinnat (API)

- **Luo varaus huoneelle**  
  - **Endpoint**: `POST /rooms/{room_id}/reservations`  
  - **Polkuparametrit**:
    - `room_id` (string): huoneen tunniste, esim. `neukkari-1`
  - **Request body (esimerkki)**:

    ```json
    {
      "start_time": "2026-01-30T09:00:00+02:00",
      "end_time": "2026-01-30T10:00:00+02:00"
    }
    ```

  - **Mahdolliset vastaukset**:
    - `200 OK`: varaus luotiin onnistuneesti, palauttaa varauksen JSON-muodossa
    - `400 Bad Request`: varaus alkaa menneisyydessä tai aikaväli ei ole validi
    - `409 Conflict`: varaus menee päällekkäin olemassa olevan varauksen kanssa

  - **curl-esimerkki**:

    ```bash
    curl -X POST "http://localhost:8000/rooms/neukkari-1/reservations" \
      -H "Content-Type: application/json" \
      -d '{
        "start_time": "2026-01-30T09:00:00+02:00",
        "end_time": "2026-01-30T10:00:00+02:00"
      }'
    ```

- **Listaa huoneen varaukset**  
  - **Endpoint**: `GET /rooms/{room_id}/reservations`  
  - **Kuvaus**: palauttaa listan varauksista annetulle huoneelle (voi olla tyhjä lista).
  - **curl-esimerkki**:

    ```bash
    curl "http://localhost:8000/rooms/neukkari-1/reservations"
    ```

- **Peruuta (poista) varaus**  
  - **Endpoint**: `DELETE /rooms/{room_id}/reservations/{reservation_id}`  
  - **Polkuparametrit**:
    - `room_id` (string)
    - `reservation_id` (integer): aiemmin luodun varauksen tunniste
  - **Mahdolliset vastaukset**:
    - `204 No Content`: varaus poistettu onnistuneesti
    - `404 Not Found`: annettua varausta ei löytynyt annetusta huoneesta
  - **curl-esimerkki**:

    ```bash
    curl -X DELETE "http://localhost:8000/rooms/neukkari-1/reservations/1"
    ```

### Liiketoimintasäännöt (business-logiikka)

- **Ei päällekkäisiä varauksia** saman huoneen sisällä
- **Ei menneisyyteen**: varauksen alkuaika ei saa olla menneisyydessä
- **Aloitus ennen lopetusta**: `start_time < end_time`


