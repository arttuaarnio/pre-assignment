from typing import Dict, List

class ReservationStore:
    """
    Yksinkertainen in-memory store varauksille.
    Avain: room_id (str)
    Arvo: lista Reservation-olioita
    """
    def __init__(self):
        self.by_room: Dict[str, List] = {}
        self.next_id: int = 1


# Jaettu yksittäinen instanssi, jota services-kerros käyttää kaikkien
# varauksien tallentamiseen tämän prosessin elinkaaren ajan.
store = ReservationStore()
