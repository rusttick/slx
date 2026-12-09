# Tool, insert, material and cutting-data standards

Goal: a tool library that matches insert specifications from Kennametal, Iscar, Sandvik and
others, with detailed alloy materials and vendor feeds and speeds for all operations. As the
user expected, this is an old problem with established standards. Statements below come from
general knowledge of the standards, plus the search results cited. **Verify against the standard
texts or vendor downloads before relying on them in code.**

## 1. The relevant standards

- **ISO 1832: indexable insert designation.** The code on every insert box, for example
  `CNMG 12 04 08-PM`. Its positions:
  - shape (C = 80° rhombic);
  - clearance angle (N = 0°);
  - tolerance class (M);
  - type, meaning hole and chipbreaker (G);
  - cutting-edge length (12, in mm);
  - thickness (04);
  - corner radius (08 = 0.8 mm);
  - optional edge condition and hand;
  - manufacturer chipbreaker suffix (`-PM`).

  The inch equivalent is **ANSI B212.4** (`CNMG 432`: 4 = 1/2" IC in 1/8ths, 3 = 3/16"
  thickness in 1/16ths, 2 = 1/32" corner radius in 1/64ths). One parser can cover both. This
  code alone gives the geometry the planner and the ProtoTRAK need: nose radius, shape, and
  clearance.
- **ISO 5608: turning toolholder designation**, for example `PCLNR 2020 K12`:
  - clamping method;
  - insert shape;
  - holder style, which sets the approach (lead) angle;
  - insert clearance;
  - hand (R/L/N);
  - shank size;
  - length;
  - insert size.

  Holder and insert together fix the cutting-edge orientation, which maps to the ProtoTRAK tool
  type (1 = RH turn/face, and so on) and to the compensation direction.
- **ISO 13399: cutting tool data representation and exchange.** A STEP-based information model
  plus a reference dictionary of properties with short codes (for example RE corner radius,
  IC inscribed circle, S thickness, KAPR approach angle). It covers inserts, holders, adaptive
  items and assemblies, with 2D (DXF) and 3D (STEP) geometry.
  - **GTC (Generic Tool Catalog)** is the vendor-neutral classification hierarchy and packaging
    built on ISO 13399. Siemens, Sandvik Coromant, Iscar and Kennametal developed it together
    ([Siemens blog][siemens]).
  - Downloads: Sandvik packages tool data by the GTC hierarchy ([Sandvik tool data][sandvik]).
    Iscar's e-catalog provides ISO 13399 `.p21` STEP files ([Iscar][iscar]). Kennametal offers
    downloads per product page and through NOVO ([Kennametal software][kmt]). Mitsubishi
    publishes ISO 13399 DXF/STEP ([MMC][mmc]).
  - Caveat: ISO 13399 describes *tools*. Vendor cutting-data recommendations (Vc, f, ap per
    grade and material) are mostly *not* part of the core 13399 exchange. They live in vendor
    catalogs and advisors (Kennametal NOVO, ISCAR ITA, Sandvik CoroPlus). How each vendor
    packages them needs checking per vendor.
- **ISO 513: application groups for hard cutting materials.** Workpiece groups P (steel), M
  (stainless), K (cast iron), N (non-ferrous), S (heat-resistant alloys and titanium) and H
  (hardened). Each carries application numbers (P10…P40). Every insert grade is rated against
  these, so this is the join key between insert grades and workpiece materials.
- **VDI 3323: workpiece material sub-groups.** A finer numbered classification within the
  P/M/K/N/S/H families, used historically in vendor cutting-data tables. Some vendors have
  their own successors (Sandvik's CMC, then MC codes such as `P1.2.Z.AN`). The mapping from a
  specific alloy (for example 4140 annealed, or 6061-T6) to these groups is what makes
  "detailed alloys" usable for cutting data.
- **DIN 4000: tabular property lists.** Used by some vendors to describe tool characteristics.
  Largely superseded by ISO 13399 for exchange.

[siemens]: https://blogs.sw.siemens.com/news/digital-cutting-tool-catalogs-iso-13399-and-gtc/
[sandvik]: https://sandvik.coromant.com/en-gb/tools/tool-data
[iscar]: https://www.iscar.com/newarticles.aspx/countryid/6/newarticleid/12040
[kmt]: https://kennametal.com/en/resources/software.html
[mmc]: https://www.mmc-carbide.com/sea/technical_information/iso/iso13399

## 2. What FreeCAD has today (in this source tree)

- **CAM tool assets.** ToolBits (`.fctb`, JSON: shape plus attributes), libraries (`.fctl`),
  shapes (`.fcstd`), managed by CAMAssets. The TurningAddon adds lathe shapes (ISO C, D, M, S,
  T, plus grooving, threading, drill and custom) with ToolPost, Mode and Compensation
  attributes.
- **Material workbench.** `.FCMat` cards with typed models. `Models/Machining/Machinability.yml`
  defines `SurfaceSpeedHSS`, `SurfaceSpeedCarbide`, `UnitCuttingForce` (k_c1.1) and
  `ChipThicknessExponent` (m_c). Generic machining cards exist for aluminium, steel, copper,
  brass and wood. There is no ISO 513 or VDI 3323 classification field.
- **Feeds & Speeds epic** (`CAM/Roadmap/Epics/FeedsAndSpeeds.md`, status PROPOSED). The chosen
  direction is a pure-function `FeedSpeedResolver` with providers consulted in order:
  1. tool presets;
  2. `MachiningRule` assets;
  3. material Machinability;
  4. formula fallback.

  It returns results with provenance (`source`, `confidence`, `warnings`) and a
  `parameters: dict[str, Quantity]` hook for turning. This is a natural home for vendor data.

## 3. Shape of a solution (for later; not this round)

- **Tool record** = ISO 1832 insert code + ISO 5608 holder code + grade + ProtoTRAK tool number
  and type. Geometry is derived from the codes, or imported from a vendor ISO 13399/GTC package
  when available.
- **Material record** = FreeCAD `.FCMat` card + ISO 513 group + VDI 3323 or vendor MC code +
  Machinability (k_c1.1, m_c).
- **Cutting-data rule** = (vendor, grade, chipbreaker, material group, operation type) →
  ranges of Vc, f and ap. This would be a `MachiningRule` asset in the F&S epic's terms, with
  the vendor catalog or advisor export as provenance.
- **Resolver**: as in the epic. The lathe-specific outputs are G96 surface speed, G99 feed per
  rev, depth per pass, and thread passes NP.

Open data question: which vendors export cutting-data recommendations in machine-readable form,
and under what licence. Check this per vendor when the time comes.
