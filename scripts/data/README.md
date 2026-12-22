# Generator source data

`whu_tile.jpg` and `whu_overlay.jpg` are 256x256 crops of real phase-1 output
panels from the `remote-sensing-segmentation` project's
`docs/building_example.png` (WHU test tile, 0.30 m/px):

- `whu_tile.jpg`: top-left input RGB panel, crop (12, 12, 524, 524) in the
  1060x1148 figure.
- `whu_overlay.jpg`: bottom-right overlay panel, crop (536, 580, 1048, 1092).

They are committed only as inputs for `scripts/gen_seg_reveal.py`; the SVG
generator needs no network access and no source-repo checkout.
