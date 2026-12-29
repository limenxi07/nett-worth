# 27. Design how the app looks

Status: ready-for-agent
Blocked by: 19, 20, 21, 26
Slice: 4
Spec: `.scratch/mvp/spec.md`, story 11
Needs from owner: Choose a design direction, and approve the finished screens before they go live

## What to build

Give the app a considered look of its own, once every detail and filter is on screen. Until then each ticket keeps to the plain style from ticket 10.

## Acceptance criteria

- [ ] The owner chooses from at least 2 clearly different directions, shown as working screens with real places at 375 px wide
- [ ] The chosen direction covers the map, pins, list, place page, filters and search, on phones and wide screens
- [ ] A place's most useful facts (nett spend, Reviews+, travel time and open now) can be compared in the list without opening each place
- [ ] Loading, empty, "Unknown" and error states are designed too, not only full ones
- [ ] Colours, type sizes and spacing are defined once in the CSS and reused
- [ ] Text contrast meets WCAG AA, nothing relies on colour alone, and everything to tap is at least 44 px
- [ ] Works by keyboard, and respects the phone's reduced motion setting
- [ ] OneMap's logo and credit stay visible
- [ ] Every browser test still passes at 375 px in Chrome and Safari engines
- [ ] The owner has approved screenshots of the finished screens

## Comments

**24 December 2026: added by the owner's request.**

- **Why this late:** ratings, menus, travel time, filters, aircon, vouchers and peak times all need room, so designing earlier would mean doing it twice. It comes before ticket 24, so the README and demo video show the finished look.
- The current style is in `app/src/style.css`: navy header, red pins and system fonts. It is a starting point, not a decision.

**24 December 2026: notes from ticket 18.** The list now shows Reviews+, spend, travel time and open now for each place, in plain text. The search box, sort and filters are plain too. With 200 places there will be many more cuisines to choose from, so the filter box will be long. "Unknown" spend and "not enough data" take as much room as real values. The list does not say if spend came from Google or has no drink prices.

**28 December 2026: notes from ticket 19.** Aircon is a section between opening hours and the menu. Vouchers and peak times will be beside it, so these short answers could share one block.

**28 December 2026: notes from ticket 20.** `VoucherAnswer.tsx` sits after aircon. The words "It may still take them" must stay with "Not found on official list". While the voucher filter is on, each place in the list has one more line.

**28 December 2026: notes from ticket 21.** "Peak times" says "Unknown" at all 20 trial places, and will at most others, so it should take little room when it does. With popular times it can be long: "Fri, lunch (11 am–1 pm, 2–3 pm) and dinner (7–9 pm)".

**29 December 2026: notes from ticket 26.** The "Date night" tag, with its note "Based on what reviews say", is in `DateNightTag.tsx`. It is under the categories, in the list and on the place page. Keep the note with the tag, and keep the tag apart from the place type and the categories. A place with no tag must show nothing, not a greyed-out tag. Only 1 of the 20 trial places has it, so design a filter result of 1 place too. Its filter is beside "Open now" and "CDC vouchers".

**29 December 2026: notes from ticket 29.** The "Report an error" link and its box are in `ReportError.tsx`. Design these states: empty, sending, sent, offline, not set up yet, too many reports, and may not have been sent. Keep what was typed on screen after every failure, and keep the note about personal details beside the text box. The link is after the menu, which can be very long, so it may be easier to find elsewhere. Keep it outside `<article>`, or give the box's heading its own styles.
