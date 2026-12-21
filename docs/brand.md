# Kolla brand guide

## Name

**Kolla** comes from the Turkish verb *kollamak*: to watch over someone, to protect them, to keep an eye on them. The product was first called "Nöbetçi" ("on duty"). That name clashed with the school's *nöbetçi öğretmen* (duty teacher) role: the sentence "Nöbetçi sends a task to the duty teacher" blurred who was who. Kolla is short, Turkish and an imperative verb; it is written the way it is read.

- Spelling: **Kolla** in running text, lowercase **kolla** in the logo.
- Tagline: **Her koridoru kollar.** ("Watches over every corridor.") Long form: *Her koridoru kollar. Doğru kişiye saniyesinde iletir.* ("Watches over every corridor. Reaches the right person within seconds.")
- One-sentence definition: Kolla is an early-warning and decision-support layer that watches school cameras, classifies each incident by severity and routes it to the right person within seconds.

## Idea

The visual language comes from three real objects:

1. **The duty vest.** Reflective yellow is the brand's only accent colour. It is used for everything that needs attention: the primary button, the live indicator, the active menu item.
2. **The school corridor.** A concrete-grey background and plain type that reads like a sign.
3. **The night shift.** Asphalt black; the security screen, the camera and the 112 console open dark, like a control room.

Kolla does not look like an "AI product"; it looks like safety equipment. No purple gradients, sparkles, magic wands or robot icons.

## Logo

The mark is the four corners of a camera viewfinder with a vest-yellow dot in the middle: *the moment in frame*. The corners take the background's text colour; the dot is always yellow.

- Source: `frontend/src/components/Brand.tsx` (`LogoMark`, `Wordmark`), favicon: `frontend/public/favicon.svg`.
- While the live connection is up, the dot pulses slowly (`live`).
- Leave clear space around the mark at least as wide as the dot's diameter. Do not rotate the mark or recolour the dot.

## Colour

| Name | Value | Use |
| --- | --- | --- |
| Vest | `#D4F22B` | Primary button, live indicator, active menu line, index label. Always carries asphalt text. |
| Asphalt | `#101311` | Rail (left menu), night screens, text. |
| Concrete | `#ECEDEA` | Day background. |
| Surface | `#FBFBFA` | Card. |
| Chalk | `#E7EBE4` | Text on dark backgrounds. |

Severity colours carry meaning and are not used for anything else:

| Level | Colour | Note |
| --- | --- | --- |
| Critical | `#E5322D` | The side bar is a red-and-black reflective stripe. |
| Medium | `#F29D12` | |
| Low | `#3166D8` | |
| Manual review | `#7A4FD1` | |
| Suppressed | `#8B918A` | |
| OK | `#1E8A4C` | |

Yellow is not used as a text colour on white (it is unreadable). Red is only for critical states and destructive actions.

## Type

- **Archivo** (variable width). Headings are wide (`font-stretch` 115–125%) and heavy (800–900), readable from a distance like a school sign. Body text is normal width.
- **Martian Mono** at 87.5% width. Labels, times, incident numbers and tool names. Capitals and wide letter spacing are used only for these small labels.
- Numbers are always set with `tabular-nums`; countdowns and statistics change with rolling digits (NumberFlow).

## Motifs

- **Reflective tape** (`HazardTape`): a 45° yellow-and-black or red-and-black band. Only on the login screen, the 112 simulation banner and the critical alarm.
- **Viewfinder frame** (`.viewfinder`): evidence frames and camera images are framed with four corner marks; `● REC` while live.
- **Index label** (`01 · YÖNETİM`): above every page title.
- **Floor plan** (`Schematic`): on the login screen, shows how the cameras watch over the school.

## Voice and language

Kolla speaks calmly, briefly and precisely, like a radio announcement. The UI copy is Turkish; examples are given with translations.

- It says what happened, where, and what to do: "Olay yerine gitmeyin. Öğrencileri uzaklaştırın." ("Do not go to the scene. Move the students away.")
- Buttons are verbs and say who is acting: "Müdahale ediyorum" ("I'm responding"), "112'yi ara" ("Call 112"), "Olay bitti, şimdi kapat" ("Incident over, close now").
- It does not exaggerate, frighten or promise. Never "prevents every attack"; always "early warning and decision support".
- It describes the place and time, not the person: "Koridor B, 10:20–10:30" ("Corridor B, 10:20–10:30"), not "the student in grade 3".
- It always says clearly when something is a simulation.

## UI components

| Component | Library |
| --- | --- |
| Tabs, switches, tooltips | Radix UI |
| Page and list animations, alarm entrance | Motion |
| Icons (bold weight) | Phosphor Icons |
| Toasts | Sonner |
| Countdown and statistic digits | NumberFlow |

Design tokens are in the `:root` and `.tone-night` blocks at the top of `frontend/src/styles.css`.
