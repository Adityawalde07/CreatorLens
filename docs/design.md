# CreatorLens AI: Design Specification

Feel: friendly, calm, professional, guided. A beginner should never feel lost or judged. The product should look designed by a person, not generated: restrained colour, consistent spacing, real content, no filler.

## 1. Brand note

The UI mockup shows the name "CreatorWise". The specification uses "CreatorLens AI". Choose one before building the landing page, logo, domain and email templates. This document uses **CreatorLens**.

## 2. Design tokens

### Colour

| Token | Value | Use |
|---|---|---|
| `--bg` | `#FFFFFF` | Page background |
| `--bg-soft` | `#F6F3FF` | Section and sidebar background (light lavender) |
| `--surface` | `#FFFFFF` | Cards |
| `--border` | `#E6E1F5` | Card and input borders |
| `--ink` | `#1F1B3A` | Primary text |
| `--ink-2` | `#5B5775` | Secondary text (meets 4.5:1 on white; the lighter `#8A86A6` is for decorative chart labels only) |
| `--primary` | `#6D4AFF` | Buttons, links, active nav, key data |
| `--primary-hover` | `#5936E6` | Hover |
| `--accent` | `#3B82F6` | Secondary data series, info |
| `--success` | `#168A5B` | Positive change, completed |
| `--warning` | `#B7791F` | Needs attention |
| `--danger` | `#C53030` | Problems, destructive actions |

Rules: one primary colour per screen area. Use colour plus an icon or label for meaning, never colour alone. Avoid heavy gradients and decorative blobs.

### Typography

- Headings: Plus Jakarta Sans (600-700). Body and UI: Inter (400-600). Both with system fallbacks. Hindi and Marathi text: Noto Sans Devanagari.
- Scale: 12 / 14 / 16 (body) / 20 / 24 / 32 / 44. Line height 1.5 for body.

### Spacing, shape, depth

- 4 px base unit: 4, 8, 12, 16, 24, 32, 48, 64.
- Radius: 8 (inputs, chips), 12 (buttons), 16 (cards).
- Shadow: one soft card shadow and one popover shadow. No stacked glows.
- Breakpoints: 360, 640, 1024, 1280. Max content width 1200.

## 3. Components

Button (primary, secondary, ghost, destructive), input with helper and error text, select, toggle, tabs, card, stat card, badge (status and confidence), tooltip, modal, toast, table, progress bar and ring, empty state, skeleton loader, stepper, date range picker, chart container, sidebar, top bar.

**Metric tooltip (required):** every metric label has an info icon. It shows a one-sentence plain definition and, where useful, "Higher is generally better" or "Compare with your own average".

**Confidence badge:** Low, Medium, High, with a tooltip explaining what drives it (amount of data, strength of pattern).

**Finding card (signature component):**

1. Title (the problem, in plain words)
2. What is happening (observed fact)
3. Evidence (small chart or numbers, with period)
4. Possible explanation and confidence badge
5. Recommended action with "Add to my plan"
6. Metric to monitor and when it will be checked

## 4. Page specifications

All pages are wired to real endpoints (see `architecture.md` section 11).

| # | Page | Content | Notes |
|---|---|---|---|
| 1 | Login / Signup | Email and password, Google sign-in, forgot password, privacy summary | Show password rules inline. "Continue with YouTube" is a connection step after login, not a login method. |
| 2 | Landing | Hero "Understand your content. Grow with confidence.", how it works (Detect, Explain, Recommend, Learn, Experiment, Measure), features, honest benefits, pricing if applicable, Get started | Real screenshots only. No fake testimonials or inflated numbers. |
| 3 | Onboarding | Platforms, niche, audience size band, goals, problems, language | Every optional question skippable. TikTok shown as "Coming soon". |
| 4 | Dashboard | Views, followers/subscribers, engagement, growth chart, top content, health summary, top 3 opportunities, quick actions | Last-synced time and a Demo data badge when relevant. |
| 5 | AI Analytics | Tabs: Overview, YouTube, Instagram, Content, Audience. Finding cards, health score breakdown, heatmaps | Score always shows its components and a "how is this calculated" link. |
| 6 | AI Assistant | Chat, suggested questions drawn from the creator's own data, evidence chips under answers | Says clearly when data is missing. No "viral" prompts. |
| 7 | Recommendations | Titles, descriptions, tags, thumbnails, ideas, posting times | Each item has Use, Copy, Save to plan. Shows why it was suggested. |
| 8 | Growth Tracking | Goals, history, recommendation tracker (status and measured result), experiments, learning path progress | Result wording: "Observed change", with caveat. |
| 9 | Settings and Security | Profile, connected platforms, permissions, 2FA, sessions, consents, download data, disconnect, delete account | Destructive actions need confirmation by typing a word. |
| 10 | Learning Path | 30-day plan by week, tasks, reminders | Linked to findings that created each task. |
| 11 | Experiment Lab | Create, track, close, result with uncertainty | Plain explanation of control groups. |
| 12 | Benchmarks | Peer comparison with method and limits | Public data only, labelled. |
| 13 | Calendar and Reports | Planner, reports list, PDF download | Reports use plain language. |

## 5. States (required on every data view)

Loading skeleton; empty with a helpful next step; error with retry; permission expired with Reconnect; metric unavailable with a reason ("Instagram does not provide this for your account type"); quota reached; offline; not enough data for predictions.

## 6. Charts

- Interactive: Recharts. Axis labels, units and tooltips always present, one message per chart, at most two series on a dashboard chart.
- Static and reports: matplotlib heatmaps in brand colours (see `creatorlens_heatmaps.py`): posting time, correlation, upload calendar, retention. Sparse cells greyed out and captions state limits.
- Provide a text summary under every chart for screen readers.
- Colour-blind safe: do not rely on red versus green alone.

## 7. Content and tone

- Plain language, short sentences, no jargon without an explanation.
- Say what happened, what it might mean, what to try. Use "might" and "suggests", not "will".
- Never shame the creator. Prefer "Your openings lose viewers early" to "Your videos are bad".
- Avoid empty phrases and emoji spam. One emoji at most in a welcome line, if any.
- Example rewrite: instead of "Retention is 28%", write "Viewers are leaving your videos earlier than in your previous uploads. Try delivering value in the first 15 seconds."

## 8. Accessibility

WCAG 2.1 AA: text contrast 4.5:1, visible focus rings, full keyboard navigation, labelled form fields, descriptive link text, reduced-motion support, alt text for charts, touch targets at least 44 px, language attribute set per user language.

## 9. Avoid

Overcrowded dashboards, more than six cards in the first screen, unexplained scores, fake data without a label, decorative buttons, autoplay motion, random gradients, stock illustrations that carry no meaning, copy that sounds like a template.

## 10. Corrections to the current mockup

- Change "Suggest viral topics" to "Suggest topics from my best videos".
- Explain the 72/100 score and the +68% growth figure.
- Replace generic insight text with finding cards that include evidence and confidence.
- Rename "Apply All Suggestions" to "Add to my plan".
- Mark TikTok as "Coming soon".
- Add missing screens: recommendation tracker, learning path, experiments, tooltips, states.

