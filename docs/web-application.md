# Web aplikacija Graf Lab

Django aplikacija omogućava učitavanje i prikaz grafova kroz browser.
Koristi postojeći Core, izvore podataka i vizualizatore.

## Pokretanje

Iz korena repozitorijuma, u aktivnom virtuelnom okruženju, instalirati
potrebne pakete i pokrenuti server:

```powershell
python -m pip install -e ./api -e ./platform -e ./xml_data_source -e ./block_visualizer
python -m pip install -r graph_explorer/requirements.txt
python graph_explorer/manage.py runserver
```

Aplikaciju otvoriti na [127.0.0.1:8000](http://127.0.0.1:8000/).

## Prvo učitavanje

1. Kliknuti **Učitaj graf**.
2. Izabrati izvor **XML** i vizualizator **Block**.
3. Uneti putanju `xml_data_source/examples/people.xml` ili izabrati taj fajl sa računara.
4. Potvrditi učitavanje. Graf se otvara u novom workspace-u.

Ponovnim učitavanjem dodaje se novi workspace. Prebacivanje između njih
obavlja se kroz kartice iznad platna. Dugme **×** na kartici zatvara taj
workspace. Zatvaranjem poslednjeg vraća se prazno platno. Ako učitavanje ne uspe, prikazuje se
poruka o grešci, a prethodni workspace ostaje sačuvan.

Sunce i mesec u gornjem desnom uglu menjaju temu. Izbor se pamti u browseru.

## Rad sa grafom

Platno se pomera prevlačenjem praznog prostora. Točkić miša i dugmad **+** i
**−** menjaju uvećanje, a **Uklopi graf** vraća ceo graf u vidljivo područje.
Čvorovi se mogu prevlačiti; detalji čvora prikazuju se prelaskom miša ili
izborom čvora tasterom Tab.

Klizač **Razmak** ponovo raspoređuje čvorove i uklapa graf u platno. Koristan
je za veće skupove i grafove sa više nepovezanih delova. Tada se poništavaju
ručno zadate pozicije čvorova. Izbor vizualizatora menja prikaz istog grafa;
ponuđeni su samo instalirani pluginovi.

**Mapa grafa (Bird View)** u donjem desnom uglu prikazuje ceo graf u istom
rasporedu kao Main View. Plavi pravougaonik označava trenutno vidljivo područje
i prati pomeranje i zumiranje platna. Mapa se osvežava i pri prevlačenju
čvorova ili promeni razmaka. Na praznom grafu nije prikazana.

## Napomene

- Uneta putanja odnosi se na računar na kom radi server. Relativne putanje računaju se od direktorijuma iz kog je pokrenut.
- Aplikacija je namenjena jednom korisniku. Workspace-ovi i poslati fajlovi čuvaju se do restartovanja servera.
- Za učitavanje D3.js biblioteke potrebna je internet veza.

## Provera

```powershell
python graph_explorer/manage.py check
python graph_explorer/manage.py test graf_lab_web
python -m pytest -q
node --test tests/javascript/test_graph_geometry.cjs
```

