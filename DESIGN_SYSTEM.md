# AccessFlow design system

Visual idea: a mobility product that feels like urban infrastructure, not a generic admin skin. The line used on the landing page is “Your world, without unnecessary barriers.”

## Color

| Token | Value | Use |
| --- | --- | --- |
| Navy | `#111827` | Headings, primary buttons, sidebar |
| Navy soft | `#1f2937` | Hover on navy |
| Teal | `#13B8A6` | Route lines and small accents |
| Teal ink | `#0F766E` | Text and focus rings on light backgrounds |
| Teal deep | `#115E59` | Filled accent buttons with white text |
| Lavender | `#E9E5FF` | Profile panels, sample-data badges |
| Paper | `#F7F8FA` | Page background |
| White | `#FFFFFF` | Cards |
| Ink | `#111827` | Body text |

White text is not placed on `#13B8A6`. Teal fills that carry text use `#115E59` or `#0F766E`. Focus is a 3px `#0F766E` ring with offset, not a color-only change.

Status is never color alone. Badges pair an icon with a word: Available, Unknown, Temporarily unavailable, Unverified, Needs review.

## Type

- Display: Fraunces, used for headlines.
- UI: Outfit, used for body, labels, and controls.
- Body size starts at `1.0625rem` with a 1.55 line height.
- Headlines use `text-wrap: balance`.

## Space, cards, controls

- Page width: `max-w-page`.
- Cards: white, large radius, soft shadow.
- Buttons: pill shape, minimum height 44px.
- Inputs: 48px minimum height, visible error border, errors tied with `aria-invalid` and `aria-describedby` where a field can fail.
- Touch targets stay at least 44px.

## Components

Sidebar and top bar for desktop. On small screens the sidebar becomes a dialog opened from Menu, and a three-item bottom bar plus Menu replaces the squeezed column.

Shared pieces: institution and service cards, journey timeline, facility status card, alert card, preference toggle, progress indicator, modal, toast, empty state, loading skeleton, confirmation dialog, building map, QR scanner.

The building map uses line pattern as well as color: solid walk, double line for a ramp, dashed stairs, dotted elevator, gray dash for unverified or unknown, thick navy for the planned route. The same route is listed in text beside the map.

Motion is limited to the landing route dash and a traveler moving along that path. `prefers-reduced-motion: reduce` sets those animations to none.

## Decisions

- Sample institutions are labeled as fictional on the pages that show them.
- Unknown facility status is labeled Unknown. It is not drawn as an accessible confirmation.
- A journey step that is still ahead is labeled Upcoming. “Pending verification” is reserved for a staff report that an administrator has not accepted.
- The live instruction is the largest text on that screen. Speech is an extra control. The words stay on the page if speech synthesis is missing.
