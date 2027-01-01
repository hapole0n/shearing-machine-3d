[English](README.md) | Polski

# shearing-machine-3d

![Maszyna się obraca, rękojeść idzie w dół i pasek aluminium odpada. Obok wykres siły na rękojeści, najwyżej 177 N](docs/assets/banner.webp)

[![CI](https://github.com/hapole0n/shearing-machine-3d/actions/workflows/ci.yml/badge.svg)](https://github.com/hapole0n/shearing-machine-3d/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-000080)](LICENSE)
![Python](https://img.shields.io/badge/Python-3.11%2B-008080)

Nożyce dźwigniowe do blachy: siedem części z zajęć CAD z grudnia 2025, teraz odtworzonych jako modele parametryczne razem z rysunkami, ruchem i siłą na rękojeści. Pasek aluminium o szerokości 60 mm i grubości 1,5 mm wymaga 177 N na końcu rękojeści.

**To jest model, a nie maszyna do zbudowania: siła jest obliczona, niczego nie zmierzono, nie ma też ogranicznika, osłony na palce ani blokady.**

![Cała maszyna: czerwona podstawa, stalowe noże, fioletowa dźwignia, łącznik w dżinsie i drewniana rękojeść](docs/assets/machine.jpg)

W grudniu 2026 jeszcze raz przejrzałem ten projekt i okazało się, że nie mógł niczego przeciąć. Dźwignia opierała się o górny nóż, zanim ostrza się spotkały, a noże nachodziły na siebie w poprzek maszyny o 2,9 mm, więc nie mogły się minąć. Po sześciu poprawkach wszystkie 31 elementów porusza się bez kolizji, co 5° od 45° do -10° sprawdza to test.

## 2025 i 2026

![Oba projekty obok siebie. W 2025 dźwignia opiera się o nóż i staje, w 2026 noże mijają się](docs/assets/both.webp)

| | Projekt z grudnia 2025 | Grudzień 2026 |
|---|---|---|
| Rękojeść do samego dołu | Dźwignia uderza w górny nóż przy -4,7° | Ogranicznika jeszcze nie ma. Cięcie kończy się przy -1,6°, dźwignia uderzyłaby w nóż przy -15,2° |
| Najniższy punkt górnego ostrza | 0,17 mm nad dolnym nożem | 4,8 mm poniżej jego krawędzi |
| Na końcu dolnego noża | Brakuje jeszcze 4,1 mm | Ostrza minęły się o 3,3 mm |
| W poprzek maszyny | Noże nachodzą na siebie o 2,9 mm | Szczelina 0,1 mm |
| Ostra strona górnego noża | Odwrócona od dolnego noża | Zwrócona do dolnego noża |

Kąty są liczone od położenia zapisanego w złożeniu z 2025 roku. Kolumna z 2026 dotyczy -10°, tam kończy się obliczenie.

![Przekrój przez oba noże: w 2025 nachodzą na siebie w poprzek o 2,9 mm, w 2026 jest między nimi szczelina 0,1 mm](docs/assets/section.png)

## Cięcie

![Górny nóż przechodzi przez blachę, obok widać siłę, kąt i przeciętą część](docs/assets/cut.webp)

Górne ostrze jest łukiem o promieniu 300 mm. Przy wewnętrznym końcu schodzi prawie płasko, dlatego cięcie zaczyna się od długiego odcinka: przy największej sile tnie naraz 30 z 60 mm, a chwilę później do 42 mm. Poniżej 5° cięcie przesuwa się na zewnątrz, po 13 do 18 mm naraz, a ręka potrzebuje mniej więcej połowy siły. Na tę blachę działa najwyżej 3,4 kN, a ręka naciska z siłą 177 N.

![Siła na rękojeści w zależności od kąta dla trzech materiałów oraz największa siła w zależności od grubości](docs/assets/force.png)

| Pasek 60 mm | 0,5 mm | 1 mm | 1,5 mm | 2 mm | Jedna ręka (250 N) przetnie |
|---|---|---|---|---|---|
| Aluminium EN AW-1050A | 45 N | 105 N | 177 N | 263 N | 1,9 mm |
| Stal DC01 | 127 N | 296 N | 502 N | 743 N | 0,8 mm |
| Stal nierdzewna 1.4301 | 233 N | 541 N | 918 N | 1360 N | 0,5 mm |

Pasek o szerokości 20 mm może być grubszy, ale liczy się jego miejsce. Przy zewnętrznym końcu dolnego noża jedna ręka przetnie 2,7 mm aluminium, 1,5 mm stali albo 1,1 mm stali nierdzewnej, przy wewnętrznym 2,4, 0,9 i 0,5 mm. Prawdziwe siły będą większe, bo obliczenie nie obejmuje tarcia ani stępionych ostrzy. Wytrzymałości i 250 N dla jednej ręki są założeniami, ich lista jest w [docs/dimensions.md](docs/dimensions.md) (po angielsku).

## 31 elementów

![Elementy rozsuwają się wzdłuż osi śrub, obok stoi lista części](docs/assets/explode.webp)

GitHub pokazuje pliki STL w 3D: wystarczy otworzyć plik i obrócić go myszą.

| Część | Widok 3D | CAD | Rysunek |
|---|---|---|---|
| Cała maszyna | [STL](models/stl/machine.stl) | [STEP](models/step/machine.step) | [8](docs/drawings/8_assembly.svg), [DXF](docs/drawings/8_assembly.dxf) |
| Podstawa | [STL](models/stl/base.stl) | [STEP](models/step/base.step) | [1](docs/drawings/1_base.svg), [DXF](docs/drawings/1_base.dxf) |
| Dolny nóż | [STL](models/stl/lower_blade.stl) | [STEP](models/step/lower_blade.step) | [2](docs/drawings/2_lower_blade.svg), [DXF](docs/drawings/2_lower_blade.dxf) |
| Górny nóż | [STL](models/stl/blade.stl) | [STEP](models/step/blade.step) | [3](docs/drawings/3_blade.svg), [DXF](docs/drawings/3_blade.dxf) |
| Łącznik | [STL](models/stl/link.stl) | [STEP](models/step/link.step) | [4](docs/drawings/4_link.svg), [DXF](docs/drawings/4_link.dxf) |
| Dźwignia z kanałem | [STL](models/stl/lever.stl) | [STEP](models/step/lever.step) | [5](docs/drawings/5_lever.svg), [DXF](docs/drawings/5_lever.dxf) |
| Rękojeść | [STL](models/stl/handle.stl) | [STEP](models/step/handle.step) | [6](docs/drawings/6_handle.svg), [DXF](docs/drawings/6_handle.dxf) |
| Docisk | [STL](models/stl/hold_down.stl) | [STEP](models/step/hold_down.step) | [7](docs/drawings/7_hold_down.svg), [DXF](docs/drawings/7_hold_down.dxf) |

[![Rysunek złożeniowy z numerami i listą części](docs/assets/assembly.png)](docs/drawings/8_assembly.svg)

[![Rysunki podstawy, górnego noża, dźwigni i docisku z wymiarami](docs/assets/sheets.png)](docs/drawings)

W [wydaniu](https://github.com/hapole0n/shearing-machine-3d/releases/latest) są filmy w pełnym rozmiarze, wszystkie arkusze w jednym pliku PDF do druku i modele w archiwum ZIP. Opisy na rysunkach są po angielsku.

## Skąd są wymiary

![Podglądy zapisane przez Inventora w grudniu 2025: złożenie i siedem części, łącznik w dżinsie](docs/assets/original.png)

Autodesk Inventor zapisał części we własnym formacie. Plik `.ipt` jest pojemnikiem z wieloma strumieniami. Jeden z nich, spakowany algorytmem zstd, zawiera dokładne powierzchnie części w binarnym formacie Autodesk ShapeManager, który wywodzi się z ACIS. Polecenie `shear read` rozpakowuje ten strumień, przechodzi przez jego rekordy od bryły do narożników i wypisuje każdą płaszczyznę, walec i narożnik w milimetrach.

Z tych liczb powstały nowe modele w Pythonie i CadQuery, raz jako projekt z 2025 roku, raz w wersji poprawionej. Testy porównują odtworzony projekt z 2025 roku ze starymi plikami:

- leży na nim wszystkie 235 narożników siedmiu części, największa odległość jest mniejsza niż 0,001 mm;
- nie ma on żadnej płaszczyzny ani otworu, których nie ma w oryginale;
- pięć objętości zgadza się z tymi, które Inventor zapisał w plikach, z dokładnością do 0,001 %, na przykład 648,663 cm³ dla podstawy;
- wszystkie elementy stoją tam, gdzie umieszcza je plik złożenia.

Szósta objętość się nie zgadza. W pliku dolnego noża została wartość sprzed zeszlifowania krawędzi, o 2,6 g za duża.

## Jak to działa

```mermaid
flowchart LR
    I[pliki Inventora, 2025] -->|shear read| G[płaszczyzny, walce, narożniki]
    G --> P[siedem części parametrycznych]
    P --> A[złożenie, mechanizm]
    A --> C[kolizje w całym ruchu]
    A --> F[siła na blachę i rękojeść]
    P --> S[STEP, STL]
    P --> D[8 arkuszy, SVG i DXF]
    A --> R[śledzenie promieni, filmy]
```

- **Mechanizm.** Dźwignia, łącznik i nóż tworzą czworobok przegubowy. Ma on rozwiązanie zamknięte, więc każdemu kątowi rękojeści odpowiada jedno położenie noża. W 2025 roku otwory łącznika były oddalone o 49,75 mm, teraz o 54,94 mm.
- **Siła.** Gdy ostrze jest zagłębione na `u` w blachę o grubości `t`, każdy milimetr ostrza wymaga `0.8 Rm (t - u)` niutonów. Program sumuje to wzdłuż zakrzywionego ostrza. Dla prostego ostrza suma jest wzorem z podręcznika `F = 0.8 Rm t² / (2 tan a)`, co sprawdza test.
- **Praca.** Energia policzona na nożu i energia policzona na ręce muszą być równe. Dla 1 mm stali obie wynoszą 10 J.
- **Wytrzymałość.** Przy 250 N na rękojeści najmocniej obciążona jest śruba, na której obraca się nóż: 56 MPa na ścinanie, 6,6 raza mniej, niż wytrzymuje śruba klasy 8.8, zanim zacznie się trwale odkształcać. Rękojeść ugina się o 0,15 mm.
- **Obrazy.** Filmy liczy program śledzący promienie światła, około 550 linii w `tools/render.py`. Karta graficzna nie jest potrzebna.

## Co poszło źle i co zmieniłem

| Co | Jak wyszło na jaw | Teraz |
|---|---|---|
| Dźwignia uderza w górny nóż i ostrza nigdy się nie spotykają | Sprawdzenie wszystkich elementów między sobą w całym ruchu | Łącznik z otworami co 54,94 mm |
| Noże nachodzą na siebie w poprzek maszyny o 2,9 mm i nie mogą się minąć | Położenia w pliku złożenia | Kieszeń w podstawie głębsza o 2,98 mm |
| Dolny nóż dłuższy od kieszeni o 5,3 mm, jego koniec tkwi w podstawie | Program znalazł 1001 mm³ wspólnej objętości | Kieszeń o długości 136 mm |
| Skos górnego noża po złej stronie | Powierzchnie oryginalnej części | Nowy nóż, lustrzane odbicie starego |
| Śruba docisku 2 mm obok swojego otworu w podstawie | 319 mm³ wspólnej objętości | Śruba w otworze i dłuższa, 55 mm, podłużny otwór docisku przesunięty o 0,3 mm |
| Górna śruba łącznika ma 25 mm i kończy się 2,4 mm wewnątrz nakrętki | Długość śruby i położenie nakrętki | Śruba 35 mm |
| W pierwszym nowym modelu wszystkie śruby były odwrócone | Na podglądzie z 2025 łby są z przodu | Łby z przodu, nakrętki z tyłu, położenia porównuje test |

## Uruchomienie

```bash
git clone https://github.com/hapole0n/shearing-machine-3d
cd shearing-machine-3d
python -m venv .venv && source .venv/bin/activate
pip install -e ".[inventor,pictures,dev]"
shear force --material steel --t 0.8     # siła dla jednej blachy
shear check                              # oba projekty, kolizje w całym ruchu
shear read coursework/brep/handle.sab    # geometria części z Inventora
shear models && shear sheets             # STEP, STL, SVG, DXF
shear results                            # wszystkie liczby z tej strony, results.json
pytest
```

Obraz: `python tools/render.py still machine.png 1200`. W Windows środowisko włącza `.venv\Scripts\activate`.

| Folder | Zawartość |
|---|---|
| `src/shear/` | części, mechanizm, siła, wytrzymałość, rysunki, odczyt plików Inventora |
| `models/` | STEP i STL |
| `docs/drawings/` | osiem arkuszy, SVG i DXF |
| `tools/` | śledzenie promieni, filmy, wykresy |
| `coursework/` | geometria i podglądy z plików z 2025 roku |

## Ograniczenia

- Niczego nie zbudowano ani nie zmierzono. Zanim ktoś wykona tę maszynę, musi ją sprawdzić osoba, która takie maszyny buduje.
- Nic nie zatrzymuje rękojeści, zanim dźwignia uderzy w nóż. Nie ma osłony na palce ani blokady.
- Siła, która rozpycha noże na boki, nie jest policzona. Wygina nóż i śruby i powiększa szczelinę.
- Blacha leży na dolnym nożu, 5 mm nad stołem. Potrzebuje podkładki o grubości 5 mm, inaczej docisk ją zegnie. W 2025 roku ta część nazywała się `stand`. Tutaj działa jako docisk: ma podłużny otwór i stoi przy ostrzu.
- Otwory mają 10,0 mm dla śrub M10, a przeguby obracają się bez tulei, tak jak w 2025 roku. Prawdziwa maszyna potrzebuje tam pasowań.
- Wytrzymałość jest sprawdzona wzorami dla belek, bez karbów, zmęczenia i zginania śrub. Klasa 8.8 śrub jest założona, gwinty nie są zamodelowane.
- STEP został wczytany z powrotem w CadQuery, a DXF w ezdxf. W innych programach CAD nie były otwierane.

## O projekcie

Projekt z zajęć z komputerowego projektowania 3D, studia pierwszego stopnia na Politechnice Lubelskiej, grudzień 2025. Kolory są takie jak w dawnym złożeniu, z łącznikiem w dżinsie i rękojeścią z drewna. Tylko noże i podkładki mają kolor stali.

Plików Inventora nie ma w repozytorium, bo każdy z nich zawiera ścieżkę folderu domowego. W `coursework/` leży to, co zostało z nich odczytane w grudniu 2026: geometria części i obrazy podglądu. Żaden commit nie ma dawnej daty.

Kontakt: mail@kropyva.com
