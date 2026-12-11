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

## Where it plugs into FreeCAD (26.3)

- **Resolver:** `Path/Tool/FeedsSpeeds/` asks a chain of providers and writes the result to the
  Tool Controller. Ours is one more provider. FreeCAD's roadmap leaves turning and vendor
  catalogue import out of its own scope.
- **Tool presets:** a ToolBit carries a `Presets` list, one record per material and operation
  type. Today a record holds surface speed (m/min) and chipload (mm/tooth); turning needs feed
  per rev and a depth-of-cut range.
- **Material:** the `Machinability` model holds surface speed for HSS and carbide, the specific
  cutting force k_c1.1 and the exponent m_c. Only five generic materials ship with it, and it
  has no ISO 513 group.
- **Importers:** none for vendor tool data (only CAMotics, LinuxCNC and FreeCAD's own formats).

## Where insert data can come from

- **The insert code itself.** ISO 1832 gives shape, clearance, size, thickness and nose radius,
  which is everything the ToolBit's geometry needs. No database.
- **Fusion tool libraries (JSON).** Autodesk publishes the schema
  (`downloads/autodesk/tooling-schema/`), and vendors publish libraries in it. A turning tool
  carries ISO 13399 codes (`RE` nose radius, `INSD` inscribed circle, `S` thickness, `SC`
  shape, `RA` relief angle; holder hand, style and angles) and presets with `v_c` (m/min),
  `f_n` (mm/rev), a material category and coolant. This is the one documented, file-based
  source of vendor cutting data found. Terms for use outside Fusion: not stated on the site.
- **ISO 13399 / GTC packages** (Sandvik, Kennametal, Iscar): geometry and classification.
  Whether they carry cutting data is unconfirmed.
- **Vendor advisors** (Sandvik CoroPlus Tool Guide, Kennametal NOVO): recommendations through
  their own apps and CAM partner add-ins. No public API found.
- **MachiningCloud:** many vendors, with speeds, feeds and depths of cut; an enterprise API
  under licence.
- **Catalogue and box label.** Every insert's grade and chipbreaker has a printed window of
  Vc, f and ap per ISO 513 group. A shop's working set is tens of rows.

## Plan

1. Insert record = ISO 1832 code + grade + chipbreaker + ProtoTRAK tool number and type. The
   code fills the ToolBit geometry.
2. Cutting-data rows = (grade, chipbreaker, ISO 513 group, operation) → Vc, f and ap ranges,
   with their source. Typed in from the catalogue first.
3. Material record = `.FCMat` + ISO 513 group + k_c1.1 and m_c.
4. A turning provider for the resolver picks the row, then limits it: finish feed from the
   nose radius and the wanted roughness (f ≈ √(8·r·Ra)), power from k_c1.1 against the
   spindle, and the control's ranges (machine profile). The result is G96 S and G99 F.
5. An importer for Fusion tooling JSON fills records 1 and 2 from a vendor file, once the
   terms allow it.
