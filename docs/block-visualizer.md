# Block Visualizer

Plugin prikazuje čvor kao pravougaonik sa naslovom i atributima. Naslov je
vrednost atributa `name`, a ako on ne postoji, koristi se ID čvora.
Svaki atribut prikazuje se u posebnom redu. Širina i visina bloka određuju
se prema tekstu, a raspored uzima u obzir veličine blokova.

`BlockVisualizerPlugin` nasleđuje `ConfigurableVisualizerPlugin` i definiše
konfiguraciju kroz `configure()`. Nasleđena metoda `render()` vraća HTML sa
podacima grafa. Zajednički renderer u platformi crta blokove i obezbeđuje
pan, zoom i prevlačenje čvorova.

Kod usmerenih grafova grane imaju strelice. Suprotne grane su zakrivljene
u različitim smerovima, a grana čiji su izvor i odredište isti čvor prikazuje
se kao petlja. Izolovani čvorovi ostaju vidljivi.

## Instalacija i provera

Iz korena repozitorijuma, u virtuelnom okruženju sa instaliranim API i Core paketima:

```powershell
python -m pip install -e ./block_visualizer
python examples/demo_block_visualizer.py
Start-Process ./examples/demo_block_visualizer.html
```

Demo koristi D3.js sa CDN-a i zahteva internet vezu. Sadrži blokove sa
različitim atributima, suprotne grane, petlju, izolovan čvor i prazan graf.

Plugin se registruje pod imenom `block` u grupi `graf_lab.visualizers`.

```python
from graf_lab_core.plugin_manager import discover_visualizers

plugin = discover_visualizers()["block"]
html = plugin.render(graph)
```
