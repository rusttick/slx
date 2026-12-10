# The native `.PT4` program format (reference only)

The project writes `.CAM`, not `.PT4` (D11). This records what the control's own files show, for
reading saved programs. Source: `machine-tests/results/round1/`, software 5.11, firmware
SLV 4.6.7 SX. There is no published specification.

## Layout

Plain text, one `KEY<tabs>VALUE` per line. Records sit between `BEGREC n` and `ENDREC`; sections
end with `ENDS`; lines of 26 dashes separate them. Values start at column 16 (column 8 for
CHAMFER and ARCDIR, 24 for USE_FIXTURE).

```
--------------------------
SECTION         HEADER
--------------------------
BEGREC          1
NAME            D:\lathe-tests\CT03AIN.PT4
VERSION         5.11 (103114.09 1980)
FIRMWARE        SLV 4.6.7 SX
PRODUCT         51      PROTOTRAK SX
SCALE           1.000000
METRIC_DISPLAY  0
USE_DWELL       0
USE_AUX         0
USE_COMMENTS    1          (EVENT COMMENTS on the header screen)
IS_TOOLPATH     0
IS_SPINDLEOFF   0
EVENT_GROUP     3          (meaning unknown)
X_HOME          19.050000  (REF POSN X home, mm)
Y_HOME          76.200000  (REF POSN Z home, mm)
USE_FIXTURE             0
ENDREC
ENDS
--------------------------
SECTION         EVENTS
--------------------------
BEGREC          2
...one record per event, each followed by a dash line...
ENDS
```

## Values

- Lengths are mm, always, with 6 decimals; METRIC_DISPLAY only chooses the display. X is a
  diameter.
- Suffix `A` / `I`: absolute / incremental. A connective event's begin point is `0.000000I`.
- Feed is mm/min. RPM is plain.
- BEGREC counts records from 1 (the header). EVENT looks like a running id, not the displayed
  number.
- COMMENT was `N0` in every event: probably the source block's N number, then the comment text.

## Event records

- **TURN** (TYPE 4): EVENT, TYPE, OK, XBEG, ZBEG, XEND, ZEND, CHAMFER, TOOL_OFFSET, TOOL, RPM,
  FEED_PER_MIN, AUXBEG, AUXEND, COMMENT.
- **ARC** (TYPE 5): EVENT, TYPE, OK, XBEG, ZBEG, XEND, ZEND, RADIUS, CHAMFER, ARCDIR,
  TOOL_OFFSET, RPM, FEED_PER_MIN, TOOL, AUXBEG, AUXEND, COMMENT. No centre. ARCDIR 1 = CW,
  2 = CCW, seen from above with the operator at the bottom of the view.
- **POSITION** (TYPE 1): EVENT, TYPE, OK, XEND, ZEND, TOOL, RPM, CONTINUE, AUXBEG, AUXEND,
  COMMENT.

Other event types have not been captured.
