# Analyysi

## 1. Mitä tekoäly teki hyvin?

- Tekoäly loi toimivan perusratkaisun, jossa kaikki endpointit, domain-mallit ja liiketoimintalogiikka olivat yhdessä tiedostossa.  
- Domain-poikkeukset ja datamallit (esim. `ReservationCreate`, `Reservation`) olivat selkeitä ja kuvaavia.  
- In-memory -tallennus oli yksinkertainen ja helposti testattava ilman tietokantaa.  
- Docstringit ja peruskommentit auttoivat hahmottamaan koodin rakennetta.  

## 2. Mitä tekoäly teki huonosti?

- Kaikki koodi yhdessä tiedostossa johti siihen, että eri vastuualueet (HTTP-endpointit, business-logiikka, tallennus) olivat sekaisin.  
- Kommentointi ja docstringit olivat vähäisiä, eikä kaikkia liiketoimintasääntöjä selitetty tarpeeksi.  
- HTTP-statusten käsittely ja virheviestit eivät olleet riittävän selkeitä (esim. 409 Conflict puuttui).  


## 3. Mitkä olivat tärkeimmät parannukset, jotka teit tekoälyn tuottamaan koodiin ja miksi?

- **Koodin jakaminen moduuleihin:** Services-kerros (business-logiikka) ja storage-kerros (in-memory store) erotettiin, mikä selkeytti vastuita ja poisti circular import -riskin.  
- **HTTP-endpointtien virhekoodien parantaminen:** Lisättiin 409 Conflict päällekkäisille varauksille, ja 404 Not Found -koodin selkeä kuvaus.  
- **Kommentointi ja docstringit:** Lisätty hyödyllisiä selityksiä, jotka auttavat ymmärtämään UTC-normalisoinnin, puoliavoimen aikavälin ja domain-poikkeusten merkitystä.  
- **Domain-logiikan vahvistaminen:** Aikavälien päällekkäisyyksien tarkistus ja UTC-normalisointi kuvattu selkeästi, jotta koodi on helpompi ylläpitää ja testata.  
- **Yksinkertainen, mutta laajennettava store:** Juokseva id ja huonekohtaiset varauslistat erillään mahdollistavat tulevaisuudessa esimerkiksi tietokantaan siirtymisen ilman suuria muutoksia services-kerrokseen.
