# 06. Evaluate menu reading

Status: ready-for-agent
Blocked by: 04, 05
Slice: 0
Spec: `.scratch/mvp/spec.md`, section 8.1
Needs from owner: Choose the second AI model. Ask first; Gemini's free tier was suggested, but Google may use what is sent and people may review it

## What to build

Add the two menu sections to the evaluation: generated menus with known answers, and two models compared on real photos.

## Acceptance criteria

- [ ] 100 menu images are generated from known dishes and prices, half with blur, tilt, glare or unusual fonts
- [ ] Exact price match is scored against 95% on clean and 85% on distorted images
- [ ] 20% of the generated set is kept aside for the final score
- [ ] Two different AI models read the same 30 real menu photos independently, before the photos are deleted, scored against 90% agreement
- [ ] The report says "agreement", never "accuracy", for the two-model comparison
- [ ] The report says generated menus are easier than real photos
- [ ] No real photo is committed
