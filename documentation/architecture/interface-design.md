# ACIP interface design

## Public site

Use a light background, a navy wordmark and a compact header with Sign in and Create account. The opening section introduces the path from resume creation to career readiness. Describe each step using the action a candidate can take and the result they can expect.

## Candidate workspace

Use a navy desktop sidebar and a collapsible mobile navigation. Group destinations around the candidate's workflow: resume, evidence, preparation and career planning. Keep the current page and primary action visible.

The dashboard starts with the target role and the most relevant next action. Follow with evidence-backed readiness, an ordered roadmap task list and recent results. Before the candidate has evidence, show the action that will produce the first result. Display dates and sources alongside available results.

Resume Studio uses a two-column editor and preview on wide screens and a stacked layout on mobile. The Digital Twin presents skill, verification status, evidence and last evaluation together. The ATS report shows matched and missing skills alongside the estimated compatibility score.

## Visual system

- Inter for interface text and headings, with a system-font fallback.
- Navy #172B4D for navigation and headings, blue #315B96 for actions, and teal #168C86 for verification.
- Background #F5F7FA, surface #FFFFFF, text #202B3C, secondary text #697586 and borders #E1E6ED.
- Green #24845A for success, amber #D89B35 for incomplete evidence and red #C94C4C for errors. Pair colors with explicit labels and use darker text when needed for contrast.
- Use consistent line icons, small corner radii, visible keyboard focus and restrained transitions. Respect reduced-motion preferences.

## Acceptance checks for implementation

- Check the public site and workspace at desktop, tablet and mobile widths.
- Confirm navigation, forms and keyboard focus work at every supported width.
- Check loading, empty, error and success states using real API responses.
- Confirm every score has an evidence source and every chart is backed by recorded data.
