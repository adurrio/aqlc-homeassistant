# AQLC brand assets

Icon and logo for the AQLC integration.

| File | Size | Use |
|---|---|---|
| `icon.png` | 256×256 | integration icon |
| `icon@2x.png` | 512×512 | hi-dpi icon |
| `logo.png` | 760×256 | wordmark (optional) |
| `logo@2x.png` | 1520×512 | hi-dpi wordmark |

Beams are shown in WRGB order (warm White, Red, Green, Blue) over water — an
aesthetic motif, not the device's real channel order (White, WFS, Blue, Red).

Regenerate with Pillow:

```bash
python brands/make_icon.py
```

## Getting the icon to show in Home Assistant

HA loads integration icons from the **home-assistant/brands** CDN keyed by
domain (`aqlc`), not from this repo. For a custom integration the icon only
appears once the assets are merged into that repo.

1. Fork <https://github.com/home-assistant/brands>.
2. Add the files under `custom_integrations/aqlc/`:
   - `icon.png` (256×256, trimmed, transparent background)
   - `icon@2x.png` (512×512)
   - optionally `logo.png` / `logo@2x.png`
3. Open a PR. Requirements: PNG, transparent background, square icon trimmed to
   content, max 2× dimensions as above.

Until the PR is merged HA shows a generic placeholder — this does not affect the
integration's functionality.
