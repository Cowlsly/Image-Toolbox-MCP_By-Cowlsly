<!-- cowlsly-labs-animated-banner -->
<p align="center"><img src="https://raw.githubusercontent.com/Cowlsly-Labs/cowlsly-labs-public-repository-template/02a22cec35154fa4c033c3008b0e090cea65b01c/assets/branding/animations/cowlsly-labs-beach-trio.gif" width="540" alt="Cowlsly Labs: Marla, Ussylia and Sascha on the beach" /></p>
<!-- /cowlsly-labs-animated-banner -->

# Image-Toolbox-MCP_By-Cowlsly

An open-source Model Context Protocol (MCP) integration for Image Toolbox, enabling AI assistants to access image conversion, editing, compression, metadata, and batch-processing workflows. Developed by Cowlsly as an independent integration with attribution to the original project.

> **Status: 0.9.0 pre-release.** Eleven tools: `image_inspect` (read-only), `image_convert` (JPEG/PNG/WebP), `image_resize`, `image_compress`, `image_rotate_flip`, `image_crop`, `image_adjust`, `image_watermark`, `image_recipe`, `image_tag` and `image_batch` (one operation on a whole folder, resumable). Waiting only on a real-phone install check before 1.0. See [roadmap.md](roadmap.md) and [docs/PROJECT_STATE.md](docs/PROJECT_STATE.md).

## Attribution

[Image Toolbox](https://github.com/T8RIN/ImageToolbox) is an Android image editor by **T8RIN (Malik Mukhametzyanov)**, licensed under Apache-2.0. This project is independent and is not affiliated with or endorsed by the Image Toolbox authors. It currently contains **no** Image Toolbox source code; image processing is done by its own Python engine built on [Pillow](https://python-pillow.org/). See [docs/audit/upstream-audit.md](docs/audit/upstream-audit.md).

## How it works

Python 3.10+ server, Pillow image engine, official MCP Python SDK over stdio. Rationale: [ADR-0001](docs/adr/0001-processing-backend.md).

You choose **one input folder**; the server can only read images inside it. Paths with `..`, symbolic links, and absolute paths outside the folder are refused. Originals are never modified. New files go into **one output folder** (default `imagetoolbox-out` inside the input folder, or `--out DIR`); existing files are never overwritten — a `-1`, `-2`… suffix is added instead. There are no shell, network or general file tools. Output rules: [ADR-0002](docs/adr/0002-output-policy.md).

| Tool | What it does |
| --- | --- |
| `image_inspect` | Format, width/height, colour mode, alpha, frames, file size, orientation, a safe EXIF subset. GPS is never returned — only whether it is present. |
| `image_convert` | Convert to `jpeg`, `png` or `webp` (quality 1–100, WebP lossless). Applies EXIF rotation, **removes EXIF/GPS**, keeps the colour profile. Optional `output_name` (no folders, no extension). |
| `image_resize` | Resize by `width`, `height` or both. `fit`: `contain` (default, keep aspect inside the box), `cover` (fill and centre-crop), `exact` (stretch). `resample`: `lanczos` (default), `bicubic`, `bilinear`, `nearest` (pixel art). Never enlarges unless `allow_upscale`. Keeps the source format (JPEG/PNG/WebP, else PNG) unless `format` is set. Same metadata rules as convert. Default name `<source>-<W>x<H>`. |
| `image_compress` | Make a file smaller. JPEG/WebP: `quality` (default 80) **or** `max_bytes` — the highest quality in `min_quality`…95 that fits is found by binary search. PNG stays lossless (optimised) unless `colors` (2–256) or `max_bytes` asks for palette reduction (largest of 256/128/…/2 colours that fits). Reports `input_bytes`, `output_bytes`, `saved_bytes`, `quality_used`/`colors_used`, `target_met`; warns `target_not_met` (smallest attempt kept) and `larger_than_source`. Keeps the source format unless `format` is set. Default name `<source>-compressed`. Tip: for photos prefer JPEG/WebP; PNG `max_bytes` on big photos is slow (≈15 s for 6 MP in the cloud test, slower on a phone). |
| `image_rotate_flip` | `rotate` 90/180/270 degrees **clockwise** and/or `flip` `horizontal` (mirror) / `vertical`; rotation happens first. Directions refer to the photo as displayed (EXIF rotation applied first). Pixel moves are exact; JPEG/lossy-WebP output is re-encoded (warning `lossy_reencode` — use `format: png` for an exact copy). Default name `<source>-rot90-flipH`. |
| `image_crop` | Either a box — `width`, `height`, optional `left`/`top` (default 0) in pixels of the displayed image — or only `aspect` (`"1:1"`, `"16:9"`…) for the largest centred crop. Boxes outside the image are refused with `[crop_out_of_bounds]` and the real size (never silently clamped). Same format/metadata rules as resize. Default name `<source>-crop-<W>x<H>`. |
| `image_adjust` | `brightness`, `contrast`, `saturation`, `sharpness` as factors (1.0 = unchanged, 0–4), `grayscale`, `autocontrast`. Transparency kept. Default name `<source>-adjusted`. |
| `image_watermark` | One line of `text` (≤ 120 chars) at one of 9 `position`s, `opacity` 0–1, `size_percent` of the shorter side, `color`, `margin_percent`. Default name `<source>-wm`. |
| `image_recipe` | Up to 10 `steps` (`resize`, `crop`, `rotate_flip`, `adjust`, `watermark`) applied in memory with **one** encode. Returns the normalised steps so the same recipe can be re-run exactly. Default name `<source>-recipe`. |
| `image_tag` | New copy whose only metadata is the `description`, `artist` and/or `copyright` you give (EXIF for JPEG/WebP, text chunks for PNG); GPS and camera data still removed. Default name `<source>-tagged`. |
| `image_batch` | Apply one `operation` (`convert`, `resize`, `compress`, `rotate_flip`, `crop`, `adjust`, `watermark`) with its `options` (same as the single tool, no `path`/`output_name`) to every image directly inside `folder` (no sub-folders; optional name `pattern` like `*.jpg`). One file at a time; a failing file is reported and the rest continue. `dry_run: true` only lists the files. Refuses (instead of truncating) more than `max_files` (default 50, max 200) or 1 GiB in total. Writes a JSON manifest (options, sources, outputs, SHA-256 checksums, failures) to the output folder. Sends progress; on cancel, finished files are kept and recorded. `resume_from: "<manifest>.json"` skips files that run finished; `retries` (0–3) retries temporary failures. Rules: [ADR-0004](docs/adr/0004-batch-processing.md). |

Input formats: JPEG (incl. multi-picture MPO), PNG, WebP, GIF, TIFF, BMP — anything else is refused with `[unsupported_format]`. Security design and known limits: [`docs/threat-model.md`](docs/threat-model.md).

Format limits: JPEG has no transparency (it is filled with white and a warning is returned); converting a JPEG to PNG/WebP does not bring back detail already lost; animated images are converted from their first frame only.

Run it (an MCP client normally launches this for you):

```sh
imagetoolbox-mcp --root ~/Pictures        # or: IMAGETOOLBOX_MCP_ROOT=~/Pictures imagetoolbox-mcp
imagetoolbox-mcp --root ~/Pictures --out ~/Pictures/converted   # optional output folder (or IMAGETOOLBOX_MCP_OUT)
```

Useful options: `--isolate SECONDS` (each operation in a child process with a hard time limit), `--max-megapixels MP` (lower memory use), `--log-format json`, `--sbom` (print a CycloneDX SBOM). Examples: [docs/examples.md](docs/examples.md); client configs: [docs/config-samples.md](docs/config-samples.md); error codes: [docs/errors.md](docs/errors.md).

Using it from an Android phone (Termux + Claude Code or Gemini CLI), and why the Claude/ChatGPT apps can't connect yet: [docs/clients.md](docs/clients.md).

Example client config (`mcpServers` style, used by many desktop clients):

```json
{ "mcpServers": { "imagetoolbox": { "command": "imagetoolbox-mcp", "args": ["--root", "/path/to/images"] } } }
```

## Install and test (developers)

```sh
python -m pip install -e .                    # Python 3.10+; pulls in pillow and mcp
python -m unittest discover -s tests -t .
imagetoolbox-mcp --version
```

Lint: `ruff check src tests && ruff format --check src tests`. Full developer guide and supported platforms: [docs/development.md](docs/development.md). Dependencies and licences: [docs/dependencies.md](docs/dependencies.md).

Termux (Android): step-by-step guide in [docs/install-termux.md](docs/install-termux.md) (VERIFY on a real phone). Check any install with `imagetoolbox-mcp --self-test` — it runs every tool on generated images in a temporary folder and prints PASS/FAIL per check. More in [CONTRIBUTING.md](CONTRIBUTING.md); security reports: [SECURITY.md](SECURITY.md).

## Licence

MIT. See [LICENSE](LICENSE).
