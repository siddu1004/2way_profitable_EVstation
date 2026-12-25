# Related work (desk search, 25 Dec 2026)

Starting list for the paper's literature section. Each entry needs a full-text check of
authors, venue and numbers before it is cited; the "how we differ" column is the claim to defend.

| # | Work | What it does | How this study differs |
|---|---|---|---|
| 1 | Techno-economic PV-powered EV charging under Indian climates, *Discover Sustainability* 6:285 (2025) — [link](https://pure.uj.ac.za/en/publications/techno-economic-analysis-and-optimized-pv-powered-ev-charging-fac/) | Grid-tied PV charging, four Indian metros, payback per city | We size against random years and the 7-year rule, not one typical year; TN tariff Order 6/2025 |
| 2 | Kota commercial station business models, *AIMS Energy* (2025) — [pdf](https://www.aimspress.com/aimspress-data/aimse/2025/6/PDF/energy-13-06-056.pdf) | Load profiles and PV/battery sizing for Rajasthan stations | Two-/three-wheeler mix, dynamic tariff layer |
| 3 | Delhi grid vs hybrid EV charging, *Mathematics* 10:924 (2022) — [link](https://mdpi.com/2227-7390/10/6/924) | Compares three configurations | Older; deterministic |
| 4 | PV/wind/BESS EV charging feasibility (Delhi), payback 6.67 y — [link](https://pure.uj.ac.za/en/publications/optimization-and-feasibility-of-renewable-energy-sources-and-batt/) | HOMER-style feasibility | Our payback is a distribution, not a point |
| 5 | Placement and sizing with renewable DG, Indian radial network, *SAE Int. J.* — [link](https://saemobilus.sae.org/articles/optimal-placement-sizing-electric-vehicle-charging-stations-renewable-distributed-generation-radial-distribution-network-india-using-digsilent-power-factory-software-14-15-01-0006) | Grid-side placement | We are station-side economics |
| 6 | PV-BESS station losses vs cost effectiveness (pv magazine summary, Nov 2025) — [link](https://www.pv-magazine.com/2025/11/20/how-to-balance-power-losses-cost-effectiveness-in-pv-bess-driven-ev-charging-stations/) | Joint siting, sizing and scheduling | — |
| 7 | Renewable EV + hydrogen station sizing, *IEEE Access* (2024), payback ~3.1 y — [link](https://doaj.org/article/79536aaa7b4d468291599e2fccbece91) | Multi-energy sizing | — |
| 8 | Khazali et al., robust microgrid sizing for EV station with PSO, *WEVJ* 15:363 (2024) — [pdf](https://eprints.whiterose.ac.uk/id/eprint/217007) | Uncertainty budget / robustness radius | Our robustness is ranked by factor impact (decay weights), not a single budget |
| 9 | Rouhani, Ardakanian, Musilek, robust battery sizing for solar charging station, IEEE PESGM (2022) — [pdf](https://cs.ualberta.ca/~oardakan/files/PESGM22.pdf) | Chebyshev bound on storage | Closest in spirit; we add tariff and customers |
| 10 | Mohammed et al., multi-objective PSO placement/sizing under uncertainty, *Energy Informatics* (Nov 2024) — [link](https://doaj.org/article/38679a59d04b47a6bf8f7cd7861c650f) | MOPSO | We compare GA/PSO/SA/MILP on one objective |
| 11 | Monte Carlo + Rao vs PSO for EV/renewable operation, *IET GTD* (Jul 2024) — [link](https://doaj.org/article/16b4bcb5e26947e2ae19882e05aa7343) | Operation under uncertainty | — |
| 12 | Online dynamic pricing for EV charging reservations (MDP), arXiv 2410.05538 (2024) — [pdf](https://export.arxiv.org/pdf/2410.05538) | Poisson arrivals, MDP pricing | Our learner estimates price response on-line from ±₹1 nudges |
| 13 | Dynamic pricing for EV charging, arXiv 2408.14169 (2024) — [link](https://arxiv.org/html/2408.14169v1) | Pricing survey / model | — |
| 14 | Field experiment on public charging prices, NBER w34600 — [link](https://www.nber.org/papers/w34600) | 40% price cut → +117% charging | A real-world elasticity to compare with our Shenzhen estimate (-0.40) |
| 15 | Ferreira, Simchi-Levi, Wang, Thompson sampling for dynamic pricing, arXiv 1802.03050 — [pdf](https://arxiv.org/pdf/1802.03050) | Bandit price learning | Base method for the online learner family |
| 16 | Online learning approach to dynamic pricing for demand response, arXiv 1404.1325 — [pdf](https://arxiv.org/pdf/1404.1325) | Regret bounds for real-time pricing | — |
| 17 | Residential EV pricing preprint (2026), elasticity -0.2 to -0.5 — [link](https://www.preprints.org/manuscript/202603.2101/v1) | Review of elasticities | Our -0.40 (CI -0.64 to -0.21) falls in this range |
| 18 | Qu et al., ST-EVCDP dataset, *Sustainable Cities and Society* (2024) — [repo](https://github.com/IntelligentSystemsLab/ST-EVCDP) | 18,061 Shenzhen chargers, 5-min, with prices | Our source for demand shape, noise and price response |

Gap we claim: no paper found that (a) sizes a 2W/3W hub against a hard payback deadline across
random years, (b) ranks the uncertainties and weights them by a decaying series, and (c) adds a
price controller that learns customer price response after the hardware is fixed.
