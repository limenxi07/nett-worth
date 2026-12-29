# What the MIT licence does not cover

The [MIT licence](LICENSE) covers the code. It does not cover the data, because much of it comes from others who did not give it an open licence:

- `app/public/data/`: facts about places, worked out from Google Maps, places' own websites, OneMap and GovTech's list of who takes CDC vouchers
- `mrt_times.json` and `mrt_transfers.yaml`: ride times from OneMap, and walks from a public spreadsheet that states no licence
- `trial_places.yaml`, and the results and test sets in `eval/` that name real places

No licence is given for these. You may read them, and run this project with them to try it out. To reuse them, get permission from their sources.

**CDC vouchers:** GovTech gave permission for this app to use its list. That permission does not pass to anyone else, so do not copy the voucher answers into another dataset. Use [CDC Vouchers GoWhere](https://www.gowhere.gov.sg/cdcvouchers) instead.
