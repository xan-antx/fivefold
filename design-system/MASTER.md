# Fivefold design system

A stock research dashboard that is honest first and premium second. The structure and checklist come from UI/UX Pro Max (`search.py --design-system`, product type "fintech stock research dashboard"). Its suggestions were changed where they broke our brief:

| Suggested | Used instead | Why |
| --- | --- | --- |
| Green accent `#22C55E` | One blue accent | Green and red are reserved for gain and loss |
| Text glow, "OLED" black | Flat graphite surfaces, hairline borders | No neon, and pure black makes text shimmer |
| Fira Code and Fira Sans from Google | Schibsted Grotesk for headings and Geist for text and numbers, stored locally | Must work offline. Both have ₹. Geist keeps commas narrow when digits are equal width; Schibsted does not |
| Dark only | Dark by default, plus a light theme designed separately | Both are required |
| Sales landing page pattern | Six work screens | This is a tool, not a brochure |

## Principles taken from other products

Layouts were studied; no logo, text, artwork or exact design was copied.

- **TradingView:** the chart owns the screen, price facts sit in one line above it, ranges sit next to it.
- **Zerodha Kite:** plain rows with aligned numbers beat a wall of boxes. Colour is rare.
- **Stripe:** one clear sentence first, then the evidence. Long explanations are folded away.
- **Linear:** a quiet rail, hairline borders, small type with strong contrast steps, instant response.
- **Kwala Intel:** answer the questions a person really asks, in order: levels, plan, what proves it wrong, why it moved. Its look was not used.
- **ui-vault** (MIT, a list of links): used only to find reference systems for dense data and paired light and dark scales.

## The signature: the vote mark

Five bars on one line, one per factor. A bar above the line is a +1 vote, below is -1, a dot is no vote. It is the logo, it is on every card of V1 to V3, and it always means the same thing. V4 has no votes: its cards show a place bar, filled to the share held now, with a mark at the share wanted. Votes are never green or red, because a vote is not a gain.

## Colour

| Token | Dark | Light | Use |
| --- | --- | --- | --- |
| `--bg` | `#0F1215` | `#F4F5F7` | Page |
| `--surface` | `#14181C` | `#FFFFFF` | Panels |
| `--raised` | `#1C2127` | `#ECEEF1` | Hover, tracks, chips |
| `--line` | `#272D34` | `#DFE3E8` | Hairlines |
| `--line-strong` | `#6B7580` | `#7D8792` | Control borders (at least 3:1) |
| `--ink` | `#ECEFF2` | `#14181D` | Main text and numbers |
| `--soft` | `#AEB6BF` | `#48515C` | Secondary text |
| `--faint` | `#8C959F` | `#5F6975` | Captions, axis text (at least 4.5:1) |
| `--accent` | `#7CB0FF` | `#1D5BD6` | Fivefold's own line, links, focus, the main button |
| `--gain` / `--loss` | `#46C08F` / `#F47E77` | `#0A7450` / `#BE342C` | Profit and loss only, always with + or − |

Pass, fail, "helped" and "did not help" use an icon and a word, not colour. In charts Fivefold is the accent, holding the stocks is ink, and the Nifty is a dashed grey: one voice and two quiet references.

## Type

Schibsted Grotesk for headings, Geist for everything else, 400 to 700. Sizes: 12, 13, 15, 17, 22, 30, 42. Numbers in rows and tables use equal-width digits and sit on the right. Large single numbers use normal digits. Text blocks stay under 68 characters per line.

## Space, shape and motion

- Spacing steps: 4, 8, 12, 16, 24, 32, 48, 64. Corners: 6 for controls, 10 for panels.
- Panels only where something is one object. Everything else is separated by space and hairlines. Shadows only on things that float.
- 140 ms for feedback, 240 ms for content. Movement only explains cause: the future drawing itself after "Reveal". All of it stops with `prefers-reduced-motion`.

## Layout

- 1200 and wider: labelled rail, content up to 1180. 760 to 1199: icon rail. Below 760: bottom bar, one column.
- Tables become stacked rows on a phone. The month table turns on its side. The page itself never scrolls sideways.

## Before shipping

- [ ] Every number matches its file, and every period shows what it can prove
- [ ] Text contrast 4.5:1, control borders 3:1, visible focus everywhere
- [ ] Every action works with the keyboard, targets are 24 px or larger (44 on a phone)
- [ ] Loading, empty and error states on every screen
- [ ] 1440, 1024 and 390 wide, dark and light, no console errors
