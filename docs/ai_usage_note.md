# AI Usage and Verification Note (Day 5)

**Project:** Crude, Rupee and Nifty Correlation Dashboard  
**Outputs Documented:** [`reports/analysis/verified_event_timeline.csv`](../reports/analysis/verified_event_timeline.csv) (`24` verified events), [`reports/analysis/event_research_sources.csv`](../reports/analysis/event_research_sources.csv) (`30` verified sources), and [`reports/analysis/one_page_insight_brief.md`](../reports/analysis/one_page_insight_brief.md) (`4` selected episodes)

---

## 1. AI Tools & Research Workflow Used

- **AI Assistant / Model:** Google Gemini coding/research agent operating in Antigravity with live web search (`search_web` grounding) and local Python URL/HTTP verification (`urllib.request`).
- **Role of AI:** AI was used strictly for **candidate event discovery, period-to-topic mapping, event-category classification, and concise synthesis**—never as an unchecked factual authority. All numerical statistics in the Day 5 insight brief come directly from validated Day 3–4 Python/CSV outputs, not AI estimates.
- **Representative Research Prompts:**
  - *"Given the statistical pattern in shortlisted period P (`period_start` to `period_end`, exact Day 4 metrics), identify candidate OPEC+, RBI, GoI, Fed/BoJ, or geopolitical supply events and the official institutions (`opec.org`, `rbi.org.in`, `pib.gov.in`, `eia.gov`, `iea.org`, `federalreserve.gov`, `boj.or.jp`, `bis.org`, `whitehouse.gov`) or major news outlets where exact dates can be verified."*
  - *"Distinguish announcement dates, effective dates, and source publication dates, and identify plausible transmission channels without asserting causal proof."*

---

## 2. Independent Verification Protocol

Every candidate event passed a four-step verification gate before entering `verified_event_timeline.csv`:

1. **Primary-first discovery:** Queried institutional domains (`opec.org`, `rbi.org.in`, `pib.gov.in`, `eia.gov`, `iea.org`, `federalreserve.gov`, `boj.or.jp`, `bis.org`, `whitehouse.gov`) before turning to secondary news outlets.
2. **Redirect resolution & live inspection:** Because web-search grounding returns `vertexaisearch.cloud.google.com/grounding-api-redirect/...` proxy links, a Python script resolved every URL to its final canonical destination, verified `HTTP 200`, and extracted page `<title>`, visible dates, and lead text snippets.
3. **Date separation:** Recorded `event_date` (when the policy action or shock occurred/took effect) separately from `publication_date` (e.g., RBI Bulletin monthly archive on `2018-08-31` documenting the `2018-08-01` MPC hike; BIS Bulletin No. 90 published `2024-08-27` analyzing the `2024-08-05` shock; EIA retrospective `2022-12-19` documenting the `2022-02-24` invasion).
4. **Exclusion of unverified or weak items:** Any candidate whose resolved URL returned `HTTP 403`, hit a paywall/login wall, redirected to a generic homepage, or lacked explicit primary documentation was **excluded** from the verified timeline.

---

## 3. Concrete Examples of AI Claims Verified, Corrected, or Rejected

| Case | AI Search Output / Claim | Outcome After Direct Inspection |
|---|---|---|
| **1. Expired RBI Press Release URLs (`Apr 17, 2020`, `May 4, 2022`, `Feb 7, 2025`)** | Search returned `rbi.org.in` redirect links claiming to point directly to `BS_PressReleaseDisplay` statements. | **Corrected:** Direct HTTP inspection revealed several older `BS_PressReleaseDisplay` URLs redirected silently to the generic homepage `https://rbi.org.in/`. Those links were **rejected** and replaced with verified persistent `FS_Notification` (`Id=11833`), official PDF (`PR154MPC04052022.pdf`), and `PublicationsView` Bulletin (`id=23137`) links (`HTTP 200`). |
| **2. June 6, 2020 OPEC+ Meeting URL Mismatch** | Search result for June 2020 OPEC+ extension cited an `opec.org` link alongside Reuters coverage. | **Corrected & Partially Rejected:** Resolving the links showed one `opec.org` link pointed to `300-19-aug-2020.html` (August JMMC) and the Reuters link redirected to a `signon.thomsonreuters.com` paywall. Both were rejected and replaced with `304-18-jun-2020.html` and `301-15-jul-2020.html` (`HTTP 200`), which explicitly confirm the `2020-06-06` extension. |
| **3. Misdated March 2026 News Redirect (`et_2026_03`)** | A search for March 2026 Brent surge returned an Economic Times URL as supporting evidence. | **Rejected:** Direct URL inspection showed the link resolved to a `2026-12-11` article (*"Brent crude falls below $85/bbl"*), unrelated to the March 2026 oil spike. Replaced with verified `HTTP 200` March 2026 reports from `iea.org`, `eia.gov`, `thehindu.com` (`2026-03-09`), and `livemint.com` (`2026-03-16`). |
| **4. Blocked Secondary Tariff Links (`spglobal.com`, `boereport.com`)** | Secondary energy-news links were returned for the `2025-04-02` U.S. tariff oil drop. | **Rejected (HTTP 403):** Excluded because actual target pages could not be inspected; retained the primary `whitehouse.gov` EO 14257 document (`HTTP 200`, `2025-04-02`) paired with OPEC's `2025-04-03` supply announcement. |
| **5. Unverified RBI FX Intervention Claims (`Oct 2024–Feb 2025` & `Mar 2026`)** | General market commentary often attributes currency stability during depreciation spells to RBI dollar sales/intervention. | **Excluded (`Uncertain`):** No direct primary RBI press release confirming specific intervention dates during `2024-10..2025-02` or `2026-03` was verified; excluded per project rules against labeling RBI actions as FX interventions without explicit primary proof. |

---

## 4. Limitations of AI-Assisted Historical Research

- **Link rot & dynamic portals:** Central bank and government web portals periodically reorganize URLs or serve dynamic pages without standardized `<meta>` publication tags, requiring manual text/date checks.
- **Paywalls & bot blocking:** Reputable wire/energy publications (`reuters.com`, `spglobal.com`, `boereport.com`) frequently block automated HTTP inspection (`403`/`login`), restricting direct verification to open primary institutions and open-access newspaper reports.
- **No causal proof:** Placing a verified macro or energy event alongside a statistical pattern (or synthesizing selected episodes in [`one_page_insight_brief.md`](../reports/analysis/one_page_insight_brief.md)) provides institutional context only; AI did not establish causation, nor do timing coincidences prove that an event caused the observed correlation change or equity return.

---

## 5. Connecting Verified Events to Statistical Research

- Verified events were mapped strictly to pre-existing, statistically identified episodes in [`event_research_shortlist.csv`](../reports/analysis/event_research_shortlist.csv) (`9` periods covering rolling extremes, monthly inverse divergences, volatility peaks, and sustained regime spells)—never cherry-picked prior to inspecting Day 4 metrics.
- For [`one_page_insight_brief.md`](../reports/analysis/one_page_insight_brief.md), `4` episodes (`2018-08..11`, `2020-02..08`, `2024-05..08`, `2026-01..03`) were selected from the `24` verified timeline entries to contrast distinct shock mechanisms (sanctions-waiver reversal, global demand collapse/rebound, FX carry-trade deleveraging, and physical oil-supply disruption) directly against observed Day 4 statistics.
