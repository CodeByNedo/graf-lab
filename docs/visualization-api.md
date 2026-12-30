# API za vizualizaciju grafa

API omogućava konfiguraciju podrazumijevane vizualizacije ili implementaciju sopstvenog prikaza i ponašanja. Oba pristupa koriste zajednički model `Graph` i vraćaju HTML string kroz ugovor `VisualizerPlugin`. API i Core nezavisni su od web frameworka.

## 1. Podrazumijevana vizualizacija

Nasljeđivanjem klase `ConfigurableVisualizerPlugin` potrebno je implementirati samo metodu `configure()`. Naslijeđena metoda `render()` priprema HTML sa podacima grafa i konfiguracijom, dok platforma obavlja iscrtavanje pomoću D3.js.

```python
from graf_lab_api.plugins import ConfigurableVisualizerPlugin
from graf_lab_api.visualization import (
    VisualizationConfig, NodeStyle, EdgeStyle,
    LabelStyle, InteractionConfig,
)


class ExampleVisualizer(ConfigurableVisualizerPlugin):
    def configure(self) -> VisualizationConfig:
        return VisualizationConfig(
            node=NodeStyle(shape="circle", color="#3498db", size=25),
            edge=EdgeStyle(color="#555555", width=2),
            node_label=LabelStyle(attribute="name", font_size=14),
            interactions=InteractionConfig(drag=False),
        )
```

## 2. Konfiguracioni parametri

| Komponenta | Parametar | Podrazumijevana vrijednost | Opis |
|---|---|---|---|
| `node` | `shape` | `circle` | Oblik: `circle` ili `rectangle` |
| `node` | `color` | `#3498db` | Boja čvora |
| `node` | `size` | `20.0` | Poluprečnik ili polovina stranice kvadrata |
| `node` | `show_attributes` | `False` | Prikaz atributa unutar pravougaonika, sa veličinom prilagođenom sadržaju |
| `edge` | `color` | `#555555` | Boja grane |
| `edge` | `width` | `1.5` | Debljina grane |
| `node_label`, `edge_label` | `visible` | `True`, `False` | Vidljivost oznaka čvorova i grana |
| `node_label`, `edge_label` | `attribute` | `None` | Atribut za sadržaj oznake |
| `node_label`, `edge_label` | `color` | `#333333` | Boja oznake |
| `node_label`, `edge_label` | `font_size` | `12.0` | Veličina teksta |
| `interactions` | `pan` | `True` | Pomjeranje prikaza |
| `interactions` | `zoom` | `True` | Uvećavanje i umanjivanje |
| `interactions` | `drag` | `True` | Povlačenje čvorova |
| `interactions` | `mouseover` | `True` | Isticanje čvora prelaskom miša |
| `VisualizationConfig` | `interaction_strategy` | `None` | Naziv registrovane strategije interakcija |

Konfiguracioni objekti su nepromjenljivi i validiraju se prilikom kreiranja. Ako atribut oznake nije zadat ili ne postoji, koristi se ID elementa.

Datumi se serijalizuju u ISO formatu, a nekonačne `float` vrijednosti kao stringovi (`nan`, `inf`, `-inf`), bez izmjene originalnog grafa.

## 3. Sopstvena vizualizacija

Za potpunu kontrolu nad prikazom potrebno je naslijediti `VisualizerPlugin` i implementirati metodu `render(graph)`. Sljedeći primjer prikazuje čvorove kao dugmad, a grane kao listu.

```python
from html import escape
from graf_lab_api.models import Graph
from graf_lab_api.plugins import VisualizerPlugin


class CustomVisualizer(VisualizerPlugin):
    def render(self, graph: Graph) -> str:
        nodes = "".join(
            f'<button type="button" class="custom-node">'
            f'{escape(node.id)}</button>'
            for node in graph.nodes_view.values()
        )

        edges = "".join(
            f"<li>{escape(edge.source)} — {escape(edge.target)}</li>"
            for edge in graph.edges_view.values()
        )

        return (
            '<div class="custom-visualization">'
            f"<div>{nodes}</div><ul>{edges}</ul></div>"
        )
```

Sopstveno ponašanje povezuje se sa generisanim HTML elementima JavaScript kodom na strani platforme. Primjer promjene boje čvora klikom:

```javascript
document.querySelectorAll(".custom-node").forEach(node => {
    node.addEventListener("click", () => {
        node.style.backgroundColor = "#e74c3c";
        node.style.color = "white";
    });
});
```

Ovaj pristup ne zahtijeva korištenje podrazumijevanog D3 renderera.

## 4. Prilagođavanje podrazumijevanog ponašanja

Plugin može koristiti podrazumijevano iscrtavanje grafa uz sopstvenu strategiju interakcija.

Strategija se bira kroz parametar `interaction_strategy`:

```python
class CustomInteractionVisualizer(ConfigurableVisualizerPlugin):
    def configure(self) -> VisualizationConfig:
        return VisualizationConfig(
            interaction_strategy="custom-click",
        )
```

Odgovarajuća JavaScript funkcija registruje se prije inicijalizacije vizualizacije:

```javascript
GrafLabVisualization.registerInteractionStrategy(
    "custom-click",
    function (context) {
        context.nodeGroups
            .style("cursor", "pointer")
            .on("click", function () {
                d3.select(this)
                    .select("circle, rect")
                    .attr("fill", "#e74c3c");
            });
    }
);
```

Platforma automatski bira strategiju na osnovu konfiguracije plugina. Ako strategija nije navedena, koristi se podrazumijevano ponašanje. Neregistrovana strategija ili pokušaj ponovne registracije istog naziva izazivaju grešku.

Sopstvena strategija zamjenjuje podrazumijevane interakcije. Za njihovo proširenje potrebno je unutar strategije prvo pozvati:

```javascript
GrafLabVisualization.applyDefaultInteractions(context);
```

Funkcija `renderDefaultGraph()` podržava i direktno prosljeđivanje strategije kao opcionog drugog argumenta. Eksplicitno proslijeđena funkcija ima prednost nad strategijom iz konfiguracije.

## 5. Statički resursi i demonstracioni primjer

Zajednički statički resursi uključeni su u instalacioni paket platforme:

```text
platform/src/graf_lab_core/static/graf_lab/
├── css/visualization.css
└── js/
    ├── graph_geometry.js
    └── visualization.js
```

Stranica učitava CSS i D3.js verzije 7, zatim `graph_geometry.js` i `visualization.js`. Nakon registracije potrebnih strategija i umetanja HTML sadržaja, podrazumijevani prikazi inicijalizuju se na sljedeći način:

```javascript
document.querySelectorAll(".graf-lab-visualization").forEach(container => {
    GrafLabVisualization.renderDefaultGraph(container);
});
```

Sopstveni prikazi koji ne koriste ovu klasu inicijalizuju se nezavisno.

Nakon instalacije API i Core paketa i aktiviranja virtuelnog okruženja, iz glavnog direktorijuma projekta pokrenuti:

```cmd
python examples/demo_visualization.py
start examples/demo_visualization.html
```

Demonstracioni primjer prikazuje:

- Podrazumijevanu vizualizaciju sa konfigurabilnim izgledom i interakcijama.
- Podrazumijevanu vizualizaciju sa sopstvenom strategijom interakcija.
- Potpuno prilagođenu vizualizaciju sa sopstvenim HTML prikazom i ponašanjem.

Za pokretanje demonstracije potrebna je internet konekcija zbog učitavanja D3.js preko CDN-a. Generisani HTML ne čuva se u Git repozitorijumu.

## 6. Trenutna ograničenja

Renderer podržava osnovni force-directed prikaz i konfigurabilne interakcije mišem.

Renderer prikazuje smjer grana i odvaja suprotne grane, paralelne grane i višestruke petlje. Web aplikacija dodaje panel sa detaljima čvora, kontrole uvećanja, uklapanje grafa i podešavanje razmaka. Tree View, Bird View i njihova sinhronizacija ostaju zasebni zadaci.

Registracija sopstvene strategije i povezivanje ponašanja prilagođenog HTML prikaza u demonstracionom primjeru obavljaju se direktno u demonstracionoj stranici.

Demonstracioni primjeri nisu konačni Simple i Block pluginovi.
