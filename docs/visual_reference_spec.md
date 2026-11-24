# Reference PDF Visual & Editorial Specification

**Inspected Source File:** `Algorithmic_Dependency_India.pdf` (6 pages; `540 × 780 pt` page geometry)  
**Purpose:** Establish the baseline visual identity for the LaTeX research manuscript (`prd.txt` §5.3 and §8.5) and align the web light-theme visual tokens (`prd.txt` §5.2).

---

## 1. Page-by-Page Structural Audit of the Reference PDF

| Page | Layout Composition | Key Elements Observed |
|---|---|---|
| **Page 1** | Two-column editorial layout (`~48% / 48%` split with subtle column gutter). | Bold uppercase sans-serif title (`Montserrat-Bold`, `16pt`) + subtitle (`Montserrat-Regular`, `12pt`) in top-left; 3-line metadata block in light grey-green tint (`#EAEFEF`) in top-right (`Sovereign Base`, `Core Gatekeepers`, `Systemic Exposure`). Left bottom uses a full-column `#EAEFEF` shaded callout band (`The Fragmentation of the Discovery Layer`). Right column features dark teal (`#0D5C61`) uppercase section banner headers with white text (`11pt`), a donut chart with side legend and `Fig 1.1` caption, a clean horizontal-ruled metrics table (`FINANCIAL DRAINAGE METRICS`) under a teal header bar, and a small italicised attribution/disclaimer footer (`Calibri`, `9pt`). |
| **Page 2** | Full-width light `#EAEFEF` page-header band (`The Digital Extraction Mechanics`, `15pt`) followed by two balanced text columns. | Each column opens with a `#0D5C61` uppercase banner header (`THE MERCHANT SQUEEZE`, `THE CONSUMER CHOICE DISTORTION`). Body text in dark charcoal (`#404040` / `#000000`, `10pt–11pt`), subsection subheads in bold (`11pt`), bulleted lists with bold lead-ins, and a boxed `#EAEFEF` summary block (`The Asymmetric Interdependency Matrix`) at bottom right. |
| **Page 3** | Full-width `#EAEFEF` page-header band (`Macroeconomic Drainage Estimation & Risk Frameworks`) -> full-width single-column analytical section + full-width heatmap matrix. | Demonstrates **single-column flexibility** for mathematical equations and wide tables (`prd.txt` §8.5). Formula highlights (`Total Outflow = ...`) set inside a soft cream/amber pill, followed by a 6-column color-coded matrix (`STRATEGIC VULNERABILITY MATRIX`) with thin `#B4B4B4` grid borders, `#EAEFEF` header row, and bottom legend. |
| **Page 4** | Full-width `#EAEFEF` header band (`Restoring Sovereignty via Open Networks`) -> two-column editorial split. | Left column: prose + bold subheadings (`Decoupling Discovery from Ad Rent`, `Retaining the Sovereign Multiplier`, `The Network Freedom Blueprint`). Right column: clean 2-column comparison table (`Open Protocol Cost Savings`) without heavy vertical grids, a horizontal bar chart (`Figure 2.1: Ecosystem Take-Rates`), and a bulleted summary block (`Network Deliverables`). |
| **Page 5** | Full-width `#EAEFEF` header band (`The Sovereign DPI Framework`) -> full-width teal banner (`WALLED GARDENS VS. OPEN NETWORKS`) -> 4-column comparison table -> dual side-by-side charts -> full-width concluding narrative. | Shows disciplined alternation between wide structured tables, dual-panel figures, and single-column concluding synthesis. |
| **Page 6** | Full-width `#EAEFEF` header band (`References, Authorship & Disclaimer`) -> single-column bibliography. | IEEE-style bracketed numbered references (`[1]`–`[14]`) with consistent structure, followed by `Credits & Authorship`, `Analytical Disclaimer`, and a centered closing statement in muted grey (`#7F7F7F`). |

---

## 2. Extracted Colour & Typography Tokens

Extracted directly via `pymupdf` from `Algorithmic_Dependency_India.pdf`:

| Token Role | Reference PDF Hex | PRD Web/Paper Token | Usage Rule in Final LaTeX Paper |
|---|---|---|---|
| **Page Background** | `#FFFFFF` (`#FEFEFE`) | `#FFFFFF` (Paper) / `#F7F7F3` (Web bg) | Pure white page background for the academic PDF. |
| **Primary Deep Teal** | `#0D5C61` | `#145C59` / `#315B48` | Section header bars / section title accents, rule accents, primary chart series. |
| **Light Grey-Green Band** | `#EAEFEF` | `#E9EFED` | Top-of-page running section band, table header shading, restrained metadata/box accents (never around ordinary body paragraphs). |
| **Body Charcoal Text** | `#404040` / `#000000` | `#292D2C` | Main serif/editorial body text for high legibility without harsh pure-black glare where charcoal is used. |
| **Muted Secondary Text** | `#7F7F7F` | `#747B75` | Captions, table notes, running headers/footers, axis tick labels. |
| **Rule / Hairline Grey** | `#B4B4B4` | `#E5E7E1` | Thin horizontal `booktabs`-style table rules and subtle separator hairlines. |
| **Negative / Alert Accent** | `#FF5757` | `#B34A45` | Muted crimson `#B34A45` preferred over bright `#FF5757` for restrained academic charts (paired with dashed/marker encodings for accessibility). |
| **Positive Accent** | `#7ED957` | `#28734F` | Deep forest green `#28734F` preferred over bright lime `#7ED957` for academic print legibility. |

**Reference PDF Fonts:** `Montserrat-Bold` (`16pt`), `Montserrat-Regular` (`12pt–15pt`), `Calibri` / `Calibri-Bold` (`9pt–12pt`).

---

## 3. Specific Academic Refinements Required (`prd.txt` §5.3 & §8.5)

While preserving the reference PDF's signature identity (white background, two-column editorial flow with single-column wide blocks for equations/tables, muted teal section headings, `#E9EFED` section bands, restrained horizontal-rule tables, numbered figures, and bracketed `[1]` references), our LaTeX manuscript must explicitly improve upon the reference PDF in the following ways:

1. **Academic Typography:** Replace informal sans-serif body (`Calibri`) with a crisp academic serif body typeface (e.g., *Libertinus Serif* / *Source Serif 4* / *Palatino/NewPX*) paired with a clean geometric sans-serif (`Montserrat` or `Source Sans 3` / `Inter`) strictly for title, section banners, table headers, and figure labels.
2. **No Decorative / Heavy Borders:** Never place thick left-side vertical bars on paragraphs and never wrap ordinary body paragraphs in shaded boxes. Reserve `#E9EFED` bands strictly for top section banners, abstract/summary callouts, and table headers.
3. **Restrained Inline Boldness:** Avoid excessive bolding inside prose paragraphs (e.g., bullet lists in the reference PDF bold long phrases); use normal weight or subtle italics for technical emphasis.
4. **Professional Mathematical Typesetting:** Replace inline plain-text formulas (as on Page 3 of the reference PDF) with properly numbered `amsmath` display equations (`\begin{equation}...\end{equation}`), immediate symbol definitions, and single-column widths for multi-term econometric specifications.
5. **Publication-Grade Tables (`booktabs`):** Replace Page 3/5 full gridlines (`\hline` + vertical bars) with clean `booktabs` (`\toprule`, `\midrule`, `\bottomrule`), decimal/tabular alignment (`siunitx` / `tabularray`), right-aligned numerals, and explicit standard errors / sample counts ($N$) / notes below every table.
6. **Chart & Figure Polish:** Fix spacing typos (e.g., `"Take-RatesA"` on Page 4 of the reference PDF), replace bright neon red/lime/yellow with our restrained `#145C59`, `#28734F`, `#B34A45`, `#4A5568` palette plus distinct line styles (solid/dashed/dotted) so charts remain readable in grayscale print, and include units, sample window, and data source notes in every caption.
7. **Full Academic Citation Hygiene:** Replace the informal report-style bibliography (Page 6) with `biblatex` / `natbib` IEEE-style numbered citations (`[1]`, `[2]`, ...) backed by our Crossref/OpenAlex-verified `references.bib` with full journal volume, issue, page numbers, and DOIs.
