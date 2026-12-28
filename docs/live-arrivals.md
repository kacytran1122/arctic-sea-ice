# Prospective LNG arrival records

Locked before collecting the first comparison. Public lists were inspected for coverage and format. No historical results from these feeds. Two independent records start on 28 December 2026.

## Port observation pilot

Every six hours check the publicly listed LNG tankers at [Nantes–Saint-Nazaire](https://swing.nantes.port.fr/fr/liste/128/arrivees) and [Milford Haven](https://vts.mhpa.co.uk/Default.aspx?id=4). Preserve the first observed future ETA, observation time and subsequent changes. Record actual arrival at the French roadstead and separate berthing when available via call details, or the [UK VTS arrival](https://vts.mhpa.co.uk/Default.aspx?id=3). Retain the original port clock as displayed. Allow two hours of clock margin for collecting future estimates. Match French calls on port event ID with ship verification, UK on normalized ship name, gross tonnage and terminal. Match only one pending record, within seven days either side of the initial estimate and after first observation. Flag missing after seven days, never infer arrival or a delay from disappearance. Show observed clock differences only. Limited lists can miss calls and no UTC offset is asserted. For noncommercial research information only, never for planning.

## Arctic test

Freeze the daily seven-day Ice trend prediction against the prior 20-year seasonal normal (±7 days, final data through issue minus eight days, Laplace smoothing), below normal signals slow. Retain issue and collection timestamps, no backfills. Require the two-day input lag, no fallback, July–November departure from Sabetta for China, Japan, South Korea, Taiwan or Hong Kong and same UTC day prediction captured before departure. Use the [scheduled delay rules](scheduled-delay.md) for a separate prospective comparison with original terminal booking and actual berth time. Require verified IMO, terminal and source documentation. Never substitute a port ETA, regional escort report, westbound call or duration for a booked delay. Count all eligible matched trips. Report detection and false alarms with denominators. The 88.2% historical slow-duration detection is a reference, not prior evidence of booked-delay skill. Do not adjust cutoffs or claim validation from sparse data.

## Operation

The update job runs `uv run python -m seaice.arrivals` after the ice issue. The arrival ledger retains first estimates, observations and changes. The public page excludes detail lookup links. The signal directory is write-once by UTC date. A missing source never creates an arrival. The dashboard flags a partial or stale feed. First observations include seven future ETAs and no linked actual arrival.

No automatic source of original Sabetta-to-Asia bookings is connected. Only independently reviewed, publishable evidence may go in data/observatory/arrival-evidence, one JSON document per departure using the scheduled-delay fields and origin Sabetta plus country. The scorer matches by UTC departure date to the fixed daily signal and excludes missing, late or out-of-window predictions. No application, credential or personal record is used.
