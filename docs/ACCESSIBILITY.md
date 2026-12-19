# Accessibility audit

Target: WCAG 2.2 level AA. Status: **PASS WITH LIMITATIONS**: automated checks pass; the manual checks below have not
all been done by a person and are listed as open.

## Automated (every CI run: `tests/e2e/a11y.js`, axe-core, WCAG 2.0/2.1/2.2 A and AA rules)

Views checked: map in 3D, 2D and table modes, country panel, rankings (light and dark), news, compare, data, method,
corrections. Result on 19 Dec 2026: no violations. Fixed in 1.1 after the first run found 11 serious issues:

* Text on risk colours: white on yellow and orange failed contrast (2.1 to 2.4:1). Pills now use dark ink on light risk
  colours and white on darker reds (all at least 4.5:1).
* Scores in lists were shown in the risk colour alone. They are now dark text with a coloured bar, and every score
  also has its level in words (Low, Guarded, Elevated, High, Severe).
* Link colour on white was 4.5:1 and on the page background 4.0:1; darkened to 6.0:1 and 5.3:1.
* The map container had an `aria-label` without a role; it is now a labelled region with `aria-roledescription="map"`.

## Built in

* **No-graphics path:** the table view lists every country with score, level, top concern and change, as a captioned
  table with column headers; it is offered automatically when the map cannot be drawn and can be chosen at any time.
* **Keyboard:** the map takes focus; arrow keys move, + and - zoom, 0 resets. Zoom, reset and full-screen buttons have
  labels. Rankings rows open with Enter. Search is a combobox with arrow-key selection. Visible focus outlines.
* **Not colour alone:** levels are written out; the compare chart uses colour plus dash patterns; the legend includes
  "No score".
* **Motion:** `prefers-reduced-motion` stops auto-rotation, pulsing rings and animated camera moves.
* **Status:** the status bar is a live region; loading failures, offline state and incomplete updates are written out
  with a Retry button.
* **Lightweight mode** removes satellite imagery and day/night shading.

## Manual checks still open (need a person with assistive technology)

| Check | Status |
|---|---|
| Screen reader pass (NVDA + Firefox, VoiceOver + Safari) through map, panel, rankings, news, compare | not done |
| 200 % and 400 % zoom, reflow at 320 px width | layout tests cover 390 px phones; 320 px not checked |
| Keyboard-only walk-through of every control, no focus traps | automated checks only |
| Touch target size (24 px minimum) on all controls | zoom and view buttons are 30 px or more; chips not measured |
| Panel tab pattern semantics (tablist/tab/tabpanel) | roles on tabs added; panel role not yet |
| Captions or text alternatives for charts beyond aria-labels | activity and compare charts have summary labels only |
