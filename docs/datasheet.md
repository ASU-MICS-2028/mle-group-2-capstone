# Datasheet: PriceWise Ghana dataset

(Draft template. Complete as the data work proceeds. Due 6 December 2026.)

## Motivation
- Purpose: forecast next-month wholesale prices and flag rises over 10%.
- Creators of the source: World Food Programme (WFP), via the Humanitarian Data Exchange.

## Composition
- Source: WFP Ghana - Food Prices. Proposal: 39,037 rows, Jan 2006 - Jul 2023, 44 markets, 26 commodities.
- Retained: crop-market series with >= 10 years of monthly wholesale prices (proposal: 42 series).
- Final counts after filtering: TODO
- Personal data: none.

## Collection process
- Two recording methods: market prices (2006-2020) and WFP aggregates (2019-2023), overlapping.
- Source flagged per row; switch behaviour reported here: TODO

## Preprocessing
- Unit harmonisation to GHS/kg; factors in `configs/units.yaml`, log in `data/processed/unit_conversions.csv`.
- Missing months flagged (`is_gap`), never filled with future values. Gap statistics: TODO
- Retrieval date and checksum of raw file: TODO

## Uses and limits
- Intended: sell-or-hold signal for farmer groups and aggregators.
- Not for: individual price guarantees, markets/crops outside the retained series.

## Licence
CC BY-IGO. Attribute WFP / HDX.
