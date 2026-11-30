# Design system

Muse should feel like an editorial studio: warm paper, charcoal type, and room for the pictures. The reference points are Linear's restraint, Framer's typography, and Firefly's focus on the asset. The interface avoids purple gradients, novelty icons, heavy cards, and emoji.

## Colour

| Token | Light | Dark | Use |
| --- | --- | --- | --- |
| `--bg` | `#F3EEE6` | `#161412` | Page canvas |
| `--bg-elevated` | `#FAF7F2` | `#1F1C19` | Panels and the studio sidebar |
| `--ink` | `#1E1A16` | `#F3EEE6` | Primary text |
| `--ink-muted` | `#6B625A` | `#A89F94` | Secondary text |
| `--line` | `#E4DCD0` | `#3A342E` | Hairline rules |
| `--accent` | `#7A5C45` | `#C4A484` | Bronze, used sparingly |
| `--accent-soft` | `#E7DDD2` | `#2A2420` | Selected preset, quiet fill |
| `--positive` | `#3E5344` | `#B7C7B8` | Delivered, success |
| `--warning` | `#8A6232` | `#E0C09A` | Waiting, review |
| `--danger` | `#7A3E36` | `#E7B2AA` | Failed |

Dark mode swaps these tokens. It does not introduce a second accent or a glow treatment. The page background stays flat.

## Type

- Display: Fraunces, optical size around 48–72 for the landing headline and 32–40 for studio titles.
- UI: Geist, 14–16px, with 12px for metadata.
- Headlines use a tight leading and a slight negative tracking on large sizes. Body copy stays at a comfortable measure, about 62 characters on the landing deck.

## Space and shape

The spacing scale is 4, 8, 12, 16, 24, 32, 48, 64, 96. Studio pages use 32px of page padding on desktop and 16px on small screens.

Radius stays at 2px for controls and 4px for image frames. Buttons are rectangular. Panels are separated with hairlines more often than with shadows. A shadow, when used, is a 1px line plus a very soft drop, never a floating card stack.

## Motion

Transitions run 180–240ms with an ease-out curve. Pages fade and rise a few pixels. Images fade in. Loading states are skeletons in `--accent-soft`. Nothing bounces.

## Components

- **Mode banner.** A full-width line under the navigation: "Demo mode. Sample assets, not live model output." Live mode will replace the sentence and the colour, and will not reuse the sample label.
- **Studio shell.** A left rail on wide screens listing Studio, New campaign, Generation, Compare, Video, Library, and Monitoring. Narrow screens fold the rail into a horizontal list under the wordmark.
- **Page header.** Eyebrow, title, and one primary action.
- **Metric.** A number, a label, and a source: Recorded, Estimated, or Simulated. Simulated numbers use the word in the label, not only a tooltip.
- **Asset frame.** A large preview, a sample or live mark, and a quiet metadata line (campaign, model, ratio).
- **Status.** A text pill with a coloured dot for draft, planning, approval, generating, review, delivered, failed, and cancelled.
- **Empty and preview states.** A title, one sentence, and no illustration character. Preview routes say which milestone adds the behaviour.
- **Skeleton.** Blocks in the accent-soft tone matching the final layout.
- **Style preset.** A row with the preset name and a one-line description. The selected row takes a bronze rule and the soft fill.
- **Buttons.** Primary is charcoal fill with ivory text. Secondary is a hairline. Tertiary is bronze text.

## Content

Sample pictures and sample plans are labelled in the frame, not only in the banner. Costs on the Milestone 1 dashboard say Simulated. The monitoring preview does not draw a chart of invented production traffic.

## Voice

Sentences are short and specific. The product name is Muse. The call to action on the landing page is Open Studio. The landing headline is exactly: "From creative brief to campaign-ready assets."
