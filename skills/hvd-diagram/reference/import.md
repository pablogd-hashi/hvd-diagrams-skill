# Importing the output

Give the person these steps with the files. Keep the part for the format they asked for.

## Figma (SVG)

1. Select the SVG files in Finder or Explorer and drag them onto the Figma canvas. Figma creates one frame per file, named after the file.
2. Or open an SVG in a text editor, copy everything, click the canvas, and paste. The pasted frame is not named after the file, so rename it.

What survives the import (confirmed on a real Figma import, 2026-11-26):

- Every label is live, editable text in Inter or JetBrains Mono. Both are built into Figma.
- Every element is a named layer: `tile-reviewer`, `zone-environment-projects`, `connector-approve`, `badge-6`. Text layers are named after their content.
- Arrowheads and start circles are separate shapes inside each connector group.
- Figma drops SVG letter spacing, so the generator never uses it.

To make the figures maintainable in Figma, turn the repeated elements (tile, workspace box, badge, pipeline cell) into components once, bind colors to a variable collection with Light and Dark modes using the palette in `style.md`, and publish them as a team library. Icon groups can be replaced with Helios library icon instances of the same name at the same size.

## draw.io (.drawio)

1. Open draw.io (desktop app or app.diagrams.net).
2. **File > Open from > Device**, or drag the `.drawio` file onto the window.

What you get:

- Each element is a draw.io group: click once to move a tile with its icon, caption and badge; click again to edit a part.
- Workspace boxes, pipeline cells and badges carry their text as the shape label, so double-click to edit.
- Connectors are native edges with an open-circle start and a block arrow. Edges that have `from`/`to` in the spec are attached and follow their elements when moved.
- Icons are embedded SVG images in the theme's color.
- Fonts load from Google Fonts through `fontSource`. Inter Medium renders as Inter Regular in draw.io, because draw.io styles have only a bold flag.

To export for Word: **File > Export as > PNG**, zoom 200%, border 0, "Transparent background" off.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Figma shows a fallback font | Inter or JetBrains Mono was not found at import | Use **Replace fonts** in the missing-font notice. |
| Layers appear in reverse order in Figma | Figma lists the top layer first; SVG draws the last element on top | Expected. |
| Icons in Figma are nested groups with a transform | The 24 px icon is scaled inside its group | **Flatten** (Cmd/Ctrl+E), or replace with a Helios instance. |
| draw.io labels shift a few pixels | Google Fonts blocked, system font substituted | Install Inter locally, or accept the shift. |
| draw.io edge jumps when a tile moves | Edge was attached to the tile group, whose bounds include the caption | Drag the edge end to the tile edge, or remove `from`/`to` for that connector. |
| Dark draw.io file looks light | The page background is in the file, but some viewers ignore it | **File > Page setup > Background**, set `#15181E`. |
