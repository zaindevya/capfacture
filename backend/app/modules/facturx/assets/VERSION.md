# Factur-X / EN 16931 + BR-FR-CTC Schematron Assets

- **Pinned Ruleset:** `v1.4.4` (EN 16931 + French `BR-FR-CTC` pre-flight rules)
- **Upgrade Path:** Ready for drop-in `v1.5` XSLT 2.0 stylesheet update (AFNOR XP Z12-012 / XP Z12-014 v1.5)
- **Execution Engine:** `saxonche` (`PySaxonProcessor.new_xslt30_processor()`) in-process, zero JVM, zero network calls.
- **Output Format:** ISO SVRL (`http://purl.oclc.org/dsdl/svrl`) `<svrl:schematron-output>`

## Covered Rules
- **EN 16931:** `BR-01`, `BR-02`, `BR-06`, `BR-07`, `BR-CO-10`, `BR-CO-15`, `BR-S-08`
- **French CTC (`BR-FR-CTC`):** `BR-FR-CTC-01` (SIREN scheme `0002` 9 digits), `BR-FR-CTC-02` (legal mentions `PMT` + operation nature `AAB`), `BR-FR-CTC-03` (French VAT ID format + TVA total consistency)
