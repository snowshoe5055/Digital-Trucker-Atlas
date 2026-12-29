# Map themes

Fun looks for the background map, picked under **Themes** at the bottom of the Key. A checkbox there shows the Saint Christopher page every time the atlas opens, with any look. `themes.js` holds the colors and
the hookup, `themes.css` the buttons and frames. Nothing but `themes.js` loads until someone picks a theme or ticks that box.

Rule: truck routes, bans, clearances and stop signs never change with a theme. They use their normal colors, or their
night mode colors on the dark themes. Background roads stay pale or grey so they can't be mistaken for a truck line.

## Art

| File | What it is | Source and license |
|---|---|---|
| `art/saint-christopher.jpg` | Holy card, "San Cristoforo" | [Saint Christopher, colour lithograph](https://commons.wikimedia.org/wiki/File:Saint_Christopher._Colour_lithograph._Wellcome_V0031886.jpg). [Wellcome Collection](https://wellcomecollection.org/works/cqs9g5tq), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Cropped and brightened. Not covered by this project's GPL license |
| Everything else in `art/` | Border, corner signs, churches, ship, compass, parchment | Drawn for this project, GPL v3 like the code |

## Fonts

From the [Fontsource](https://fontsource.org) packages, all under the SIL Open Font License 1.1 (the license files are in `fonts/`):
Uncial Antiqua (`medieval`), Press Start 2P (`pixel`), VT323 (`terminal`) and Orbitron (`neon`). The files in `glyphs/`
are the same letters turned into the format the map draws with.
