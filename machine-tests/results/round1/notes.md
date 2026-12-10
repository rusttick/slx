
Files: `CT00AIN.PT4`, `CT03AIN.PT4` (saved by the control, pasted as text; tabs may have become
spaces), `AIR.CAM` (a hand-written program, which opened and ran as expected).
Only CT00AIN and CT03AIN were run. In CT00AIN.PT4 the tool was edited to 20 by hand before
saving.

## Control

- Software 5.11 firmware SLV 4.6.7 SX, product 51 PROTOTRAK SX.
- Options: Advanced Features yes, TRAKing yes, network no.
- Open As list: PT4, DXF, LX2, CAM.
- Advanced Features is visibly active: VERIFY PART key is active, the header has EVENT COMMENTS,
  and ABS SET on the RPM field turns it into SURFACE SPEED.
- Service code 129 is "arc accuracy" (value not recorded).
- USB folder used: `D:\lathe-tests`.

## CT00AIN (bare program)

Became 4 events: TURN (0, 0.1)→(0, 0); TURN →(0.5, 0); TURN →(1.0, −0.25); POSITION (1.7, 0.1).
- The first G00 made no event: it became the begin point of the first TURN.
- The last G00 became a POSITION (CONTINUE 1). M30 and % made no event.
- S500 → RPM 500. F5.0 → feed 5.0 in/min. T10 M06 → tool 10. Tool offset 0 (centre),
  chamfer 0.
- Header: program name CT00AIN, event comments YES. Each event's comment is `N0`. In other
  programs a comment `(step 5)` showed as `N0 step 5`, so the converter probably writes the
  block's N number (0 when absent) in front of the comment text.

## CT03AIN (arc direction)

- G03 (meant as convex corner) → ARC, ARCDIR 2, drawn **concave**.
- G02 (meant as concave fillet) → ARC, ARCDIR 1, drawn **convex**.
- Both radii 0.2500, so I is a radius increment (as a diameter, the G02 radius would have been
  0.1250).
- The ARC record stores end point and radius only, not the centre.
- Event ids in the file ran 5–12 (CT00AIN had used 1–4), though the screen showed 1–8: the
  EVENT field looks like a running id, not the displayed number.

## AIR.CAM

Worked as expected, with `%` and comments before `O0023`, G80, G96, G99, lower-case comments.
Which speed and feed fields the events got was not recorded.
