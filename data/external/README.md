# External benchmark data

`cirium_otp_2024.csv` — hand-transcribed from **Cirium On-Time Performance Review 2024**
(Airlines & Airports, published January 2025), full calendar year 2024.

- Gulf carriers: *Middle East & Africa Airlines Report — Top 10 Winners* table (report p.40).
- US carriers: *North America* leading-airlines table, as published in Cirium's
  2024 results announcement: https://www.cirium.com/thoughtcloud/most-on-time-airlines-airports-2024-revealed-cirium/
- `otp_arrival` = % of flights arriving within 14:59 of scheduled gate arrival
  (Cirium's definition, equivalent to the DOT 15-minute standard).
- `completion_factor` = % of scheduled flights operated (100% minus cancellations).
- `total_flights` is blank where Cirium's published table does not state it.

**Not like-for-like with the main analysis.** The BTS data is 2015, flight-level, US
domestic only, with delay causes. This file is 2024, airline-level, network-wide.
Compare carriers *within* this file; do not chart these figures against the 2015 BTS rates.
