# Tool, insert, material and cutting-data standards (for later)

From general knowledge of the standards; verify against the texts before coding.

- **ISO 1832** insert code (`CNMG 12 04 08-PM`): shape, clearance, tolerance, type, edge length,
  thickness, corner radius (08 = 0.8 mm), chipbreaker. Inch form **ANSI B212.4** (`CNMG 432`,
  radius in 1/64"). Gives nose radius and shape, which the control needs.
- **ISO 5608** holder code (`PCLNR 2020 K12`): clamping, insert shape, approach angle, hand,
  shank. Holder plus insert gives the ProtoTRAK tool type and compensation side.
- **ISO 13399 / GTC:** vendor-neutral tool data exchange (STEP, property codes such as RE, IC,
  KAPR). Sandvik, Iscar, Kennametal and Mitsubishi publish it. Cutting-data recommendations are
  mostly **not** in it; they live in vendor advisors (NOVO, ITA, CoroPlus).
- **ISO 513:** material groups P M K N S H. The join key between insert grades and materials.
- **VDI 3323** (and vendor successors such as Sandvik MC codes): finer material sub-groups.

FreeCAD today: ToolBits (`.fctb`), the Material workbench `Machinability` model (surface
speeds, k_c1.1, m_c), and a proposed Feeds & Speeds resolver
(`CAM/Roadmap/Epics/FeedsAndSpeeds.md`) with providers and provenance. No ISO 513 field.

Plan: tool record = ISO 1832 + ISO 5608 + grade + ProtoTRAK number and type. Material record =
`.FCMat` + ISO 513 + vendor code. Cutting-data rule = (vendor, grade, chipbreaker, material
group, operation) → Vc, f, ap, as a Feeds & Speeds provider. Open question: which vendors
export cutting data in machine-readable form, and under what licence.
