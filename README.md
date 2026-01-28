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

### Rajapinnat

- **Luo varaus**  
  `POST /rooms/{room_id}/reservations`

  Request body:

  ```json
  {
    "start_time": "2026-01-30T09:00:00",
    "end_time": "2026-01-30T10:00:00"
  }
  ```

- **Listaa huoneen varaukset**  
  `GET /rooms/{room_id}/reservations`

- **Peruuta varaus**  
  `DELETE /rooms/{room_id}/reservations/{reservation_id}`

### Liiketoimintasäännöt (business-logiikka)

- **Ei päällekkäisiä varauksia** saman huoneen sisällä
- **Ei menneisyyteen**: varauksen alkuaika ei saa olla menneisyydessä
- **Aloitus ennen lopetusta**: `start_time < end_time`


