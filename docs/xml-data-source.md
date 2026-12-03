# XML plugin za učitavanje grafova

XML plugin čita dokument i od njegovih podataka pravi čvorove, grane i atribute
zajedničkog modela `Graph`. Pravila važe za različite XML dokumente, nezavisno
od toga da li opisuju osobe, proizvode ili druge podatke.

## Kako od XML dokumenta nastaje graf

Na sledećem primeru vide se osnovni elementi mapiranja:

```xml
<people>
    <person id="ana">
        <name>Ana</name>
        <age>25</age>
        <phone>00111</phone>
        <phone>00222</phone>
        <friend ref="marko"/>
    </person>
    <person id="marko">
        <name>Marko</name>
        <age>30</age>
        <friend ref="ana"/>
    </person>
</people>
```

Korenski element `people` postaje čvor. Oba elementa `person` takođe postaju
čvorovi jer imaju sopstvene atribute i decu. Njihovi ID-jevi su `ana` i `marko`,
a grane ih povezuju sa korenskim čvorom. Čvorovima bez `id` parser dodeljuje
generisani identifikator.

Elementi `name` i `age` predstavljaju jednostavna polja osobe. Pošto nemaju
decu ni XML atribute i pojavljuju se po jednom kod roditelja, postaju njegovi
atributi. Ana zato dobija `name="Ana"` i `age=25`, pri čemu je starost broj.

Dva elementa `phone` imaju isti naziv pod istim roditeljem. Svaki postaje
zaseban čvor povezan sa Anom, čime se čuvaju obe vrednosti.

Element `friend` sa atributom `ref` označava vezu ka već identifikovanoj osobi.
Reference u primeru formiraju grane `ana → marko` i `marko → ana`, odnosno ciklus.

Rezultat ima **pet čvorova i šest grana**. Graf je usmeren. Strukturne grane idu
od roditelja ka detetu, a referentne od roditelja elementa sa `ref` ka odredištu.

## Podaci koji se čuvaju na čvorovima i granama

XML atributi prenose se u atribute odgovarajućeg čvora. Na primer,
`<person id="ana" age="25"/>` daje čvor `ana` sa atributom `age=25`.
Atributi `id` i `ref` rezervisani su za identifikaciju i povezivanje.

Naziv XML elementa čuva se u atributu `@tag`. Tako čvor osobe ima
`@tag="person"`. Tekst elementa koji je predstavljen čvorom čuva se u
`@text`, pa telefonski čvorovi iz primera imaju `@tag="phone"` i
`@text="00111"`, odnosno `@text="00222"`.

Svaka grana ima atribut `label` sa nazivom elementa zbog kojeg je nastala.
Veza od korena ka osobi ima oznaku `person`, a veza između prijatelja `friend`.

Ako roditelj već ima XML atribut istog naziva kao jednostavno dete, dete
postaje zaseban čvor. Na primer, u `<item name="A"><name>B</name></item>`
vrednost `A` ostaje atribut roditelja, dok je `B` tekst deteta predstavljenog čvorom.

## Tipovi i prazne vrednosti

Parser uklanja početne i završne razmake i pokušava da prepozna tip vrednosti.
Ista pravila primenjuje na XML atribute i tekstualne vrednosti.

| XML vrednost | Vrednost u grafu | Tip |
|---|---|---|
| `25`, `-12` | Celi broj | `int` |
| `1.25`, `0.5`, `1e3` | Decimalni broj | `float` |
| `2026-12-03` | Datum | `date` |
| `Ana`, `true`, `false` | Tekst | `str` |
| `00123` | Tekst sa sačuvanim vodećim nulama | `str` |
| Prazna vrednost | `""` | `str` |

Decimalni zapis zahteva cifre sa obe strane tačke. Neispravan datum ili broj
koji bi dao beskonačnu `float` vrednost ostaje tekst.

Bez XML šeme parser zaključuje tip iz samog zapisa. Zato se `123` tumači kao
broj čak i ako predstavlja šifru, dok `00123` ostaje tekst.
ID-jevi i reference uvek se čuvaju kao tekst.

Prazan jednostavan element, poput `<name/>`, daje atribut `name=""`.
Ako prazan element zbog svojih atributa ili ponavljanja postane čvor,
dobija `@text=""`.

## Povezivanje preko referenci

Parser prvo kreira sve čvorove, pa tek onda povezuje grane. Zato Ana može
da referencira Marka iako je on naveden kasnije u dokumentu.

Referentni element sadrži samo atribut `ref`, bez dece i tekstualnog
sadržaja. Korenski element mora predstavljati čvor. Početni i završni
razmaci uklanjaju se iz ID-jeva i referenci.

Prazan ili dupliran `id`, prazan `ref` i referenca ka nepostojećem čvoru
prijavljuju se kao greške.

## Mešoviti tekst i XML prostori imena

Kod sadržaja poput `<p>Pre <b>važno</b> posle</p>`, roditeljski čvor dobija
`@text="Pre posle"` i atribut `b="važno"`. Tekst neposredno pre i posle dece
spaja se razmakom. Ovakvo mapiranje čuva vrednosti, ali nije namenjeno
rekonstrukciji originalnog redosleda XML teksta.

Za XML prostore imena zadržava se zapis `{uri}naziv` koji daje XML parser.
Na primer, `<a:name xmlns:a="urn:example">Ana</a:name>` koristi naziv
`{urn:example}name`. Time se razlikuju isti nazivi iz različitih prostora imena.

## Instalacija i primer učitavanja

Iz korena repozitorijuma, u virtuelnom okruženju sa instaliranim API paketom:

```powershell
python -m pip install -e ./xml_data_source
```

Plugin se poziva metodom `load()` sa obaveznim parametrom `path`:

```python
from graf_lab_xml import XMLDataSourcePlugin

plugin = XMLDataSourcePlugin()
graph = plugin.load({"path": "xml_data_source/examples/people.xml"})

print(len(graph.nodes_view))  # 5
print(len(graph.edges_view))  # 6
```

Parametar `path` je obavezan. Relativna putanja računa se od direktorijuma iz
kog je pokrenut Python, pa je primer predviđen za pokretanje iz korena repoa.

U istom direktorijumu sa primerima nalaze se i `acyclic_people.xml` i
`cyclic_people.xml`. Oba imaju po 200 osoba i korenski čvor, ukupno 201 čvor.
Prvi prikazuje strukturu bez ciklusa, a drugi povezuje osobe referencama u ciklus.

Ako putanja nedostaje, fajl nije dostupan, XML je neispravan ili reference
nisu validne, plugin prijavljuje grešku i učitavanje se prekida.

Nakon instalacije, Core pronalazi plugin pod imenom `xml` u grupi
`graf_lab.data_sources`.
