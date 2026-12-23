# 08. Work out aircon and evaluate it

Status: ready-for-agent
Blocked by: 02, 04
Slice: 0
Spec: `.scratch/mvp/spec.md`, story 6, 6.7, 8.1
Needs from owner: None

## What to build

Label aircon evidence from reviews and photos and apply the rules. This is built now because slice 0 needs every evaluation pass mark; it appears in the app in ticket 19.

## Acceptance criteria

- [ ] Needs at least 2 pieces of evidence with at least 80% agreement, giving Yes, No or Partial; otherwise Unknown. Unit tested
- [ ] Reviews and photos that disagree give Unknown
- [ ] Stalls in a hawker centre use the centre's value from `areas.yaml`
- [ ] The evidence count is stored, e.g. 3 reviews and 2 photos
- [ ] The evaluation uses 10 open-air hawker stalls and 10 restaurants in air-conditioned malls, without telling the AI where they are or using the centre-wide value
- [ ] The report scores answers other than Unknown against 85% correct, and also shows how many were Unknown
