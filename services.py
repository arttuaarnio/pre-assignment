from datetime import datetime, timezone
from typing import List

from pydantic import BaseModel, field_validator

from storage import store


class ReservationCreate(BaseModel):
    """
    Malli uuden varauksen luontia varten.

    Tässä kerroksessa malli edustaa kutsujan (esim. API:n) toimittamaa
    syötettä ilman varaus-ID:tä tai huoneen tunnistetta. Validointi
    varmistaa liiketoimintasäännön "aloitus ennen lopetusta".
    """

    start_time: datetime
    end_time: datetime

    @field_validator("end_time")
    @classmethod
    def end_must_be_after_start(cls, v: datetime, info) -> datetime:
        """
        Varmistetaan, että loppuaika on aloitusaikaa myöhemmin.

        Tämä on puhtaasti liiketoimintasääntö: API voi silti ottaa vastaan
        mitä tahansa arvoja, mutta domain-tasolla emme salli nollapituista
        tai "negatiivista" varausta.
        """
        start = info.data.get("start_time")
        if start is not None and v <= start:
            raise ValueError("end_time must be after start_time")
        return v


class Reservation(ReservationCreate):
    """
    Varaus, jolla on palvelun generoima tunniste.

    Perii aikakentät ReservationCreate-luokalta ja lisää domainille
    olennaiset metatiedot: varauksen yksilöivä ID sekä huoneen tunniste.
    """

    id: int
    room_id: str


class ErrorResponse(BaseModel):
    """
    Yksinkertainen virhevastaus, jota käytetään rajapintakerroksessa.

    Services-kerros ei ole HTTP-riippuvainen, mutta samaa mallia voidaan
    hyödyntää myös dokumentaatiossa.
    """

    detail: str


class ReservationInPastError(Exception):
    """
    Domain-poikkeus, joka kuvaa menneisyyteen osuvaa varausta.

    Tämä luokka ei tiedä mitään HTTP-koodeista; FastAPI-kerros päättää,
    miten poikkeus muunnetaan HTTP-statukseksi (tässä: 400 Bad Request).
    """


class ReservationOverlapError(Exception):
    """
    Domain-poikkeus päällekkäisestä varauksesta saman huoneen sisällä.

    Käytetään, kun uusi aikaväli leikkaa jonkin olemassa olevan varauksen
    kanssa; HTTP-kerros mappaa tämän koodiin 409 Conflict.
    """


class ReservationNotFoundError(Exception):
    """
    Domain-poikkeus, kun pyydettyä varausta ei löydy annetusta huoneesta.

    Tämän avulla services-kerros voi ilmaista "not found" -tilanteen ilman,
    että sen tarvitsee tuntea HTTP-protokollaa.
    """


def get_now_utc() -> datetime:
    """
    Palauttaa nykyhetken timezone-tietoisena UTC-ajassa.

    Käytämme aina timezone-tietoisia aikaleimoja, jotta vältymme
    offset-naive/aware -vertailuvirheiltä ja epäselvyyksiltä eri
    aikavyöhykkeiden välillä.
    """
    return datetime.now(timezone.utc)


def ensure_utc(dt: datetime) -> datetime:
    """
    Varmistaa, että datetime on timezone-tietoinen ja UTC-ajassa.

    - Jos aikaleima on naive (ei tzinfoa), tulkitsemme sen UTC-ajaksi.
    - Jos aikaleima sisältää aikavyöhykkeen, konvertoimme sen UTC:hen.
    Näin kaikki liiketoimintapäätökset tehdään yhtenäisessä ajassa.
    """
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def reservations_overlap(a_start: datetime, a_end: datetime, b_start: datetime, b_end: datetime) -> bool:
    """
    Tarkistaa, menevätkö aikavälit [a_start, a_end) ja [b_start, b_end) päällekkäin.

    Väli tulkitaan puoliavoimena: loppuhetki ei enää kuulu varaukseen.
    Tämä mahdollistaa peräkkäiset varaukset, joissa toisen varauksen
    aloitusaika on täsmälleen toisen loppuaika.
    """
    return a_start < b_end and b_start < a_end


def create_reservation_for_room(room_id: str, payload: ReservationCreate) -> Reservation:
    """
    Luo uuden varauksen huoneelle.

    Tässä funktiossa sovelletaan keskeiset liiketoimintasäännöt:
    - varaus ei saa alkaa menneisyydessä
    - varaukset eivät saa mennä päällekkäin saman huoneen sisällä
    Funktio ei tunne HTTP:ää, vaan kommunikoi virheistä domain-poikkeuksin.
    """
    now = get_now_utc()
    start_utc = ensure_utc(payload.start_time)
    end_utc = ensure_utc(payload.end_time)

    # Estetään menneisyyteen alkavat varaukset vertaamalla normalisoitua
    # aloitusaikaa nykyhetkeen. Käytetään <=, jotta "nyt" ei ole sallittu
    # aloitushetki, vaan varauksen tulee olla tulevaisuudessa.
    if start_utc <= now:
        raise ReservationInPastError("Reservation cannot start in the past")

    # Huonekohtaiset varaukset säilytetään yksinkertaisessa in-memory-
    # rakenteessa storage.store.by_room. Tämä mahdollistaa helpon
    # jatkokehityksen esim. tietokantakerrokseen.
    room_reservations: List[Reservation] = store.by_room.setdefault(room_id, [])

    # Tarkistetaan päällekkäisyydet jo olemassa oleviin varauksiin.
    # Kaikki aikaleimat normalisoidaan UTC:hen ennen vertailua.
    for existing in room_reservations:
        if reservations_overlap(
            start_utc,
            end_utc,
            ensure_utc(existing.start_time),
            ensure_utc(existing.end_time),
        ):
            raise ReservationOverlapError("Reservation overlaps with an existing reservation")

    # Luodaan ja tallennetaan varaus käyttäen juoksevaa in-memory -id:tä.
    # Tämä on yksinkertainen ratkaisu, joka on helppo korvata esim.
    # tietokannan auto-increment -avaimella myöhemmin.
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
    """
    Listaa kaikki annetun huoneen varaukset.

    Palauttaa aina listan: jos huoneella ei ole varauksia, lista on tyhjä.
    Tämä tekee rajapinnan käytöstä yksinkertaisempaa kutsujalle.
    """
    return store.by_room.get(room_id, [])


def delete_reservation_for_room(room_id: str, reservation_id: int) -> None:
    """
    Poistaa varauksen annetusta huoneesta.

    Jos huonetta tai varausta ei löydy, funktio ei palauta None, vaan
    heittää ReservationNotFoundError-poikkeuksen. API-kerros kääntää
    tämän HTTP 404 -vastaukseksi.
    """
    room_reservations: List[Reservation] = store.by_room.get(room_id)
    if not room_reservations:
        raise ReservationNotFoundError("Reservation not found")

    # Etsitään poistettava varaus lineaarisesti listasta. Tämä on riittävän
    # yksinkertainen ja toimiva ratkaisu pieneen in-memory -toteutukseen.
    for idx, res in enumerate(room_reservations):
        if res.id == reservation_id:
            room_reservations.pop(idx)

            # Kun huoneen kaikki varaukset on poistettu, poistetaan myös
            # huoneen avain in-memory -tietorakenteesta, jotta se ei jää roikkumaan.
            if not room_reservations:
                store.by_room.pop(room_id, None)
            return

    raise ReservationNotFoundError("Reservation not found")