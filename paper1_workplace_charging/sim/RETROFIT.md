# Campus charging retrofit | Coimbatore

**Decision, 22 December 2026.** Do not budget ₹50,000 for a new 25-rider installation. Request a site assessment first. A seven-year option exists only conditionally in the tested layouts. It depends on reusing suitable idle EV infrastructure and confirming real demand. No equipment order or installation is authorized by this study.

## Proposed layout

Use one existing sheltered parking row near a compliant campus distribution board and the existing rooftop PV connection. Keep building loads first. Use the existing meter or inverter data for scheduling only. Each fixed charging point needs its own protected final circuit and compatible OEM vehicle charger. Local hardwired protection works independently of the scheduler, internet or language models. A shared booking system reads solar surplus, reserves employee slots and posts student prices for remaining capacity. Record start and end meter readings per session. Confirm meter acceptance, API support, fees, tariff control and offline limits with the vendor before selection.

A 15-point option seats 15 riders in the middle slot and up to 10 more in the adjacent slot. Slots run 09:15–11:45, 11:45–14:15 and 14:15–16:45. At 500 W, 1.17 kWh takes 140.4 minutes, leaving 9.6 minutes to change riders. Verify actual taper, time to move bikes and attendance. The 7.5 kW modeled simultaneous demand is not an electrical design rating. A 3.3 kW outlet does not make a 500 W vehicle charger faster. Require engineering approval for connected load and independently enforceable limits. No manual adapters, extension boards or multiway taps.

## Indian price screen

| Reference listing | Unit ₹ | 9 points ₹ | 15 points ₹ |
|---|---:|---:|---:|
| [Bolt.Earth Pro 3.3 kW](https://bolt.earth/ev-charging-products/smart-sockets-for-all-evs) | 5,499 | 49,491 | 82,485 |
| [ABB DS201 M C16 APR30](https://shop.in.abb.com/ds201-m-c16-apr30-rcbo.html) | 5,388 | 48,492 | 80,820 |
| [Havells copper cable benchmark](https://electricbasket.in/shop/product/consumer/wires-consumer/havells-copper-cable-3-core-2-5mm-per-meter/) at ₹166/m, illustrative 5 m route per point | 830 | 7,470 | 12,450 |
| Partial materials | 11,717 | 105,453 | 175,755 |

These listings are cost comparators only. No approval of this combination, conductor size, residual protection type or breaking capacity is implied. Integrated MCB alone does not demonstrate residual current or earth-loss protection. [Installation terms](https://bolt.earth/installation-policy) require a site-specific quote. Include distribution equipment, isolation, earth monitoring, surge and lightning protection, mounting, containment, fire provisions, testing, labour, tax, freight and recurring charges. For a small trial two new points use ₹23,434 of these materials and leave ₹26,566 under ₹50,000 for all remaining work. Two points cannot serve 25 riders in a day and have no demonstrated seven-year return.

## Safety and acceptance

Use a licensed electrical contractor and campus electrical engineer to verify feeder capacity, protective coordination, EV-compatible residual and DC fault protection, earthing integrity and automatic earth-continuity disconnection, input/output protection, weather and impact protection, isolation, fire precautions and testing records. Keep emergency disconnection independent of software. Check the exact EVSE certificate and connector arrangement, including the protective-earth requirements of the connected vehicle and OEM charger. Obtain commissioning records before operation. Do not omit required protection to meet budget.

See [CEA 2023 regulations 124–128](https://www.cea.nic.in/api/dashboardReports/view-pdf/en/211b389d-59eb-4ca3-bb2e-39c71452b709) and [Ministry of Power guidelines, clauses 8–10, 14 and Annex I](https://beeindia.gov.in/WriteReadData/L45218/2841453721548450.pdf). Confirm applicable amendments, TN distribution licensee conditions and separate treatment of paid student access. Permission for employees on an existing connection alone does not establish permission for the assumed paid tariffs.

## Financial gate

Run python retrofit.py using the [prior study dependencies](DYNAMIC.md). [All seven layouts](results/retrofit.json) use 300 paired paths, 9% discount, 10 initial student visits/day, 21.81% growth proxy, 1.05 kWh potential student demand per visit, 90% employee attendance, and full employee energy on attendance days. Annual upkeep is ₹2,000 plus ₹120 per point. Fixed employee slots replace ideal instantaneous reassignment. Student requests remain divisible, so student revenue is optimistic. New 900 W scenarios require verified sustained OEM charging capability. Prices and campus conditions are hypothetical.

| Points and assumed employee power | Median recovery at ₹50k | Median seven-year capital ceiling |
|---|---:|---:|
| 5 × 900 W | >15 years | ₹1,925 |
| 8 × 900 W | 10 years | ₹27,220 |
| 9 × 500 W | 12 years | ₹10,922 |
| 12 × 500 W | 9 years | ₹29,590 |
| 15 × 500 W | 8 years | ₹38,195 |

With 15 idle, suitable points and zero displaced revenue, seek an all-in incremental quote up to ₹30,000 for assessment, any necessary upgrades, setup and commissioning. This is a spending limit, not a price quote. At [₹30k](results/reuse_30000.json), 278/300 paths recover by year seven. At [₹35k](results/reuse_35000.json), 215/300 do. At ₹50k only 15/300 do. Half weekend demand pushes the ₹30k case to year nine. The 90% ceiling of ₹31,317 leaves only about ₹262/year of additional recurring cost at a ₹30k spend over seven years. If existing chargers already earn revenue, deduct that baseline and rerun. Without verified idle equipment and an installed quote, treat this option as unproven.
