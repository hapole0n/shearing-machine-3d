# Where the numbers come from

Five kinds of numbers are in this repository. **Read** means taken from the Inventor files of December 2025 with `shear read` or from the matrices of the assembly. **Changed** means different from 2025 on purpose. **Standard**, **assumed** and **chosen** were not in the files.

| Size | Value | Source |
|---|---|---|
| The dimensions of the seven parts on the sheets 1 to 7, except the ones marked as changed | see the sheets | read, `tests/test_parts.py` compares them with the files |
| Positions of the 31 pieces | `src/shear/data/inventor.json` | read |
| Materials: steel for the base and both blades, carbon steel for the handle, stainless steel for the lever and the hold-down | densities 7.85 and 8.0 g/cm³ | read from the properties of the files |
| Colours | red, purple, violet, denim, wood, gold | read, the blades were green and glass and are shown as steel |
| Material of the link | steel, 7.85 g/cm³ | assumed, the file has only "general" with 1.0 g/cm³ |
| Distance of the holes in the link | 54.94 mm, in 2025 it was 49.75 mm | changed: 50° instead of 45° on the same arc |
| Pocket for the lower blade | 7.73 mm deep and 136 mm long, in 2025 it was 4.75 mm and 130 mm | changed |
| Upper blade | the mirror image of the old one, so that the sharp side looks at the lower blade. It is a new part, the old one cannot be mounted that way | changed |
| Hold-down | moved by 2.98 mm with the blade and by 0.3 mm onto the axis of the hole, its bolt goes through the hole and not 2 mm beside it | changed |
| Bolts | the hold-down has M10 x 55 instead of 50, the upper bolt of the link has 35 instead of 25 | changed |
| Gap between the blades | 0.1 mm | chosen, about a tenth of the thickness of the sheet |
| Range of the calculation | lever from 45° down to -10° | chosen. No piece stops the lever there. The cut is over at -1.6°, the lever would hit the blade at -15.2° |
| Broken edges, ISO 2768-m, "edge ground" | notes on the sheets | chosen for the new sheets |
| Heads of the bolts 16 x 10 mm, nuts 16 x 9.5 mm, washers 20 x 2 mm | ISO 4762, ISO 4034, ISO 7090 | standard, quoted from knowledge, no document was open |
| Tensile strength Rm | aluminium 145, steel DC01 410, stainless steel 750 MPa | assumed: upper end of the usual ranges, the certificate of the sheet decides |
| Shear strength | 0.8 Rm | assumed, a usual rule |
| Hand | 250 N, 270 mm from the inner end of the handle | assumed |
| Yield limits | S235 for handle and link, 190 MPa for the lever, class 8.8 for the bolts | assumed |

`shear results` writes every calculated number of the README into `results.json`.
