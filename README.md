# MappolChat

Proximity voice chat voor MapleStory. Het programma leest je positie van de minimap
en zet het volume van andere spelers harder naarmate je dichter bij ze staat.

Het kijkt alleen naar pixels op je scherm (een klein stukje rond de minimap, een paar
keer per seconde). Het leest of verandert niets in het geheugen van het spel.

## Status

- [x] Stap 1: positie uitlezen van de minimap
- [ ] Stap 2: server die bijhoudt wie waar staat
- [ ] Stap 3: spraak via WebRTC met volume op afstand
- [ ] Stap 4: spelers in aangrenzende maps horen

## Installeren (Windows)

1. Installeer [Python 3.10 of nieuwer](https://www.python.org/downloads/) en vink
   "Add Python to PATH" aan.
2. Open een opdrachtprompt in deze map en voer uit:

   ```
   pip install -e .
   ```

Installeer ook [Git](https://git-scm.com/download/win) en haal de code op met
`git clone https://github.com/nilse1337/MappolChat.git`. Het programma haalt daarna bij elke
start zelf de nieuwste versie binnen; je hoeft nooit zelf te pullen.

## Gebruiken

Start MapleStory, ga in een map staan en voer uit:

```
mappolchat calibrate
```

Je ziet een screenshot van het spel. Sleep een rechthoek om de minimap en druk op Enter.
Dit wordt bewaard in `config.json`.

Daarna:

```
mappolchat watch       # toont live je positie, het aantal spelers en een map-code
mappolchat snapshot    # bewaart de minimap als plaatje in screenshots/
mappolchat read X.png  # leest een opgeslagen minimap-plaatje uit
```

`watch` toont je positie van 0.000 (links/boven) tot 1.000 (rechts/onder). De map-code
is een vingerafdruk van de minimap: spelers in dezelfde map krijgen (bijna) dezelfde code.

## Kleuren aanpassen

Klopt de kleur van de stippen niet voor jouw versie, zet dan in `config.json` bijvoorbeeld:

```json
"markers": {"self": {"rgb": [255, 221, 0], "tolerance": 45}}
```

Namen: `self` (jij), `other` (andere spelers), `party`, `npc`, `portal`.

## Testen

```
pip install -e .[dev]
pytest
```
