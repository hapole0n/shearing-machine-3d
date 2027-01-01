English | [Polski](README.pl.md)

# shearing-machine-3d

![The machine turns, the handle goes down and a strip of aluminium falls off. The chart beside it shows the force on the handle, at most 177 N](docs/assets/banner.webp)

[![CI](https://github.com/hapole0n/shearing-machine-3d/actions/workflows/ci.yml/badge.svg)](https://github.com/hapole0n/shearing-machine-3d/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-000080)](LICENSE)
![Python](https://img.shields.io/badge/Python-3.11%2B-008080)

A lever shear for sheet metal: seven parts from a CAD course in December 2025, now rebuilt as parametric models with drawings, motion and the force on the handle. A strip of aluminium, 60 mm wide and 1.5 mm thick, needs 177 N at the end of the handle.

**This is a model, not a machine to build: the force is calculated, nothing was measured, and there is no stop, no guard for fingers and no lock.**

![The whole machine: red base, steel blades, purple lever, a link in denim and a wooden handle](docs/assets/machine.jpg)

In December 2026 I looked at the design again and found that it could not cut anything. The lever landed on the upper blade before the edges met, and the blades overlapped sideways by 2.9 mm, so they could not pass each other. After six corrections all 31 pieces move without a collision, a test checks it every 5° from 45° to -10°.

## 2025 and 2026

![Both designs side by side. In 2025 the lever lands on the blade and stops, in 2026 the blades pass each other](docs/assets/both.webp)

| | Design of December 2025 | December 2026 |
|---|---|---|
| Handle all the way down | The lever hits the upper blade at -4.7° | No stop yet. The cut is over at -1.6°, the lever would hit the blade at -15.2° |
| Lowest point of the upper edge | 0.17 mm above the lower blade | 4.8 mm below its edge |
| At the end of the lower blade | 4.1 mm still open | 3.3 mm past each other |
| Sideways | The blades overlap by 2.9 mm | A gap of 0.1 mm |
| Sharp side of the upper blade | Looks away from the lower blade | Looks at the lower blade |

The angles count from the position in the assembly file of 2025. The column of 2026 is for -10°, where the calculation ends.

![Section across both blades: in 2025 they overlap sideways by 2.9 mm, in 2026 there is a gap of 0.1 mm](docs/assets/section.png)

## The cut

![The upper blade goes through the sheet, the force, the angle and the parted share are shown beside it](docs/assets/cut.webp)

The upper edge is an arc with a radius of 300 mm. It comes down almost flat at the inner end, so the cut begins with a long piece: 30 of the 60 mm are being cut at the largest force and up to 42 mm a moment later. Below 5° the cut runs outwards, 13 to 18 mm at a time, and the hand needs about half the force. At most 3.4 kN act on this sheet, while the hand presses with 177 N.

![Force on the handle over the angle for three materials, and the largest force over the thickness](docs/assets/force.png)

| Strip of 60 mm | 0.5 mm | 1 mm | 1.5 mm | 2 mm | One arm (250 N) cuts |
|---|---|---|---|---|---|
| Aluminium EN AW-1050A | 45 N | 105 N | 177 N | 263 N | 1.9 mm |
| Steel DC01 | 127 N | 296 N | 502 N | 743 N | 0.8 mm |
| Stainless steel 1.4301 | 233 N | 541 N | 918 N | 1360 N | 0.5 mm |

A strip of 20 mm may be thicker, and its place matters. At the outer end of the lower blade one arm cuts 2.7 mm of aluminium, 1.5 mm of steel or 1.1 mm of stainless steel, at the inner end 2.4, 0.9 and 0.5 mm. Real forces will be higher, because friction and worn edges are not in the calculation. The strengths and the 250 N of one arm are assumptions, [docs/dimensions.md](docs/dimensions.md) lists them.

## 31 pieces

![All pieces move apart along the axes of their bolts, the parts list stands beside them](docs/assets/explode.webp)

GitHub turns the STL files in 3D: open one and drag it with the mouse.

| Part | 3D view | CAD | Drawing |
|---|---|---|---|
| Whole machine | [STL](models/stl/machine.stl) | [STEP](models/step/machine.step) | [8](docs/drawings/8_assembly.svg), [DXF](docs/drawings/8_assembly.dxf) |
| Base | [STL](models/stl/base.stl) | [STEP](models/step/base.step) | [1](docs/drawings/1_base.svg), [DXF](docs/drawings/1_base.dxf) |
| Lower blade | [STL](models/stl/lower_blade.stl) | [STEP](models/step/lower_blade.step) | [2](docs/drawings/2_lower_blade.svg), [DXF](docs/drawings/2_lower_blade.dxf) |
| Upper blade | [STL](models/stl/blade.stl) | [STEP](models/step/blade.step) | [3](docs/drawings/3_blade.svg), [DXF](docs/drawings/3_blade.dxf) |
| Link | [STL](models/stl/link.stl) | [STEP](models/step/link.step) | [4](docs/drawings/4_link.svg), [DXF](docs/drawings/4_link.dxf) |
| Lever with channel | [STL](models/stl/lever.stl) | [STEP](models/step/lever.step) | [5](docs/drawings/5_lever.svg), [DXF](docs/drawings/5_lever.dxf) |
| Handle | [STL](models/stl/handle.stl) | [STEP](models/step/handle.step) | [6](docs/drawings/6_handle.svg), [DXF](docs/drawings/6_handle.dxf) |
| Hold-down | [STL](models/stl/hold_down.stl) | [STEP](models/step/hold_down.step) | [7](docs/drawings/7_hold_down.svg), [DXF](docs/drawings/7_hold_down.dxf) |

[![Assembly drawing with numbers and the parts list](docs/assets/assembly.png)](docs/drawings/8_assembly.svg)

[![Drawings of the base, the upper blade, the lever and the hold-down with their dimensions](docs/assets/sheets.png)](docs/drawings)

The [release](https://github.com/hapole0n/shearing-machine-3d/releases/latest) has the films in full size, all sheets as one PDF for printing and the models as a ZIP file.

## How the sizes came out of the old files

![The previews that Inventor saved in December 2025: the assembly and seven parts, the link in denim](docs/assets/original.png)

Autodesk Inventor saved the parts in its own format. An `.ipt` file is a container with many streams. One of them is packed with zstd and holds the exact surfaces of the part in the binary format of Autodesk ShapeManager, which goes back to ACIS. `shear read` unpacks this stream, follows its records from the body to the corners and prints every plane, cylinder and corner in millimetres.

The new models are written with these numbers in Python with CadQuery, once as the design of 2025 and once corrected. The tests compare the rebuilt design of 2025 with the old files:

- all 235 corners of the seven parts lie on it, the largest distance is below 0.001 mm;
- it has no plane and no hole that the original does not have;
- five volumes agree with the ones Inventor wrote into the files within 0.001 %, for example 648.663 cm³ for the base;
- all pieces stand where the assembly file puts them.

A sixth volume does not agree. The one in the file of the lower blade is from before its edge was relieved, 2.6 g too much.

## How it works

```mermaid
flowchart LR
    I[Inventor files, 2025] -->|shear read| G[planes, cylinders, corners]
    G --> P[seven parametric parts]
    P --> A[assembly, linkage]
    A --> C[collisions over the stroke]
    A --> F[force on sheet and handle]
    P --> S[STEP, STL]
    P --> D[8 sheets, SVG and DXF]
    A --> R[ray tracer, films]
```

- **Linkage.** Lever, link and blade form a four-bar linkage. It has a closed solution, so every angle of the handle gives one position of the blade. In 2025 the link had 49.75 mm between its holes, now it has 54.94 mm.
- **Force.** Where the edge is `u` deep in a sheet of the thickness `t`, every millimetre of it needs `0.8 Rm (t - u)` newtons. The program adds this up along the curved edge. For a straight edge the sum is the textbook formula `F = 0.8 Rm t² / (2 tan a)`, a test checks it.
- **Work.** The energy counted at the blade and the energy counted at the hand have to be the same. For 1 mm of steel both are 10 J.
- **Strength.** With 250 N at the handle the most loaded place is the blade pivot: 56 MPa in shear, 6.6 times less than a class 8.8 bolt takes before it yields. The handle bends by 0.15 mm.
- **Pictures.** The films come from a ray tracer of about 550 lines in `tools/render.py`. It needs no graphics card.

## What went wrong and what I changed

| What | How it came out | Now |
|---|---|---|
| The lever hits the upper blade and the edges never meet | All pieces were checked against each other over the stroke | Link with 54.94 mm between the holes |
| The blades overlap sideways by 2.9 mm and cannot pass each other | Positions in the assembly file | Pocket in the base 2.98 mm deeper |
| Lower blade 5.3 mm longer than its pocket, its end stands in the base | The program found 1001 mm³ of shared volume | Pocket 136 mm long |
| Relief of the upper blade on the wrong side | Surfaces of the original part | New blade, the mirror image of the old one |
| Bolt of the hold-down 2 mm beside its hole in the base | 319 mm³ of shared volume | Bolt in the hole, slot moved by 0.3 mm, bolt 55 mm |
| Upper bolt of the link 25 mm long, it ends 2.4 mm inside its nut | Length of the bolt and place of the nut | Bolt 35 mm long |
| All bolts were the wrong way round in the first new model | The preview of 2025 shows the heads in front | Heads in front, nuts behind, a test compares the positions |

## Run it

```bash
git clone https://github.com/hapole0n/shearing-machine-3d
cd shearing-machine-3d
python -m venv .venv && source .venv/bin/activate
pip install -e ".[inventor,pictures,dev]"
shear force --material steel --t 0.8     # force for one sheet
shear check                              # both designs, collisions over the stroke
shear read coursework/brep/handle.sab    # geometry of an Inventor part
shear models && shear sheets             # STEP, STL, SVG, DXF
shear results                            # all numbers of this page, results.json
pytest
```

A picture: `python tools/render.py still machine.png 1200`. On Windows activate with `.venv\Scripts\activate`.

| Folder | What |
|---|---|
| `src/shear/` | parts, linkage, force, strength, drawings, reader for Inventor |
| `models/` | STEP and STL |
| `docs/drawings/` | eight sheets, SVG and DXF |
| `tools/` | ray tracer, films, charts |
| `coursework/` | geometry and previews out of the files of 2025 |

## Limitations

- Nothing was built and nothing was measured. Before anybody makes this machine, somebody has to check it who builds such machines.
- Nothing stops the handle before the lever hits the blade. There is no guard for fingers and no lock.
- The force that pushes the blades apart sideways is not calculated. It bends the blade and the bolts and opens the gap.
- The sheet lies on the lower blade, 5 mm above the table. It needs a strip of 5 mm under it, otherwise the hold-down bends it. The part was called `stand` in 2025. Here it works as a hold-down: it has a slot and stands next to the edge.
- The holes are 10.0 mm for M10 bolts and the pivots turn without bushes, as in 2025. A real machine needs fits there.
- Strength is checked with beam formulas, without notches, fatigue and the bending of the bolts. Class 8.8 of the bolts is assumed, threads are not modelled.
- STEP was read back with CadQuery and DXF with ezdxf, no other CAD program was tried.

## About

Coursework for Computer Aided Design in 3D, first degree at Lublin University of Technology, December 2025. The colours are the ones of the old assembly, with the link in denim and the handle in wood. Only the blades and the washers are shown in the colour of steel.

The Inventor files are not in the repository, because each of them holds the path of a home folder. In `coursework/` lies what was read out of them in December 2026: the geometry of the parts and the preview pictures. No commit carries an old date.

Contact: mail@kropyva.com
