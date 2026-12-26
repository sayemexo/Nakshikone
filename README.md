# Mehndi Design Gallery

A mobile-friendly, Pinterest-style gallery for browsing, saving, and downloading mehndi designs. No frameworks and no build step.

## Files

- `index.html` — Public gallery page that loads designs exclusively from `designs.json`
- `admin.html` — Upload page powered by ImgBB API v1 to upload images and manage `designs.json`
- `designs.json` — JSON list of designs (thumbnail for grid, full image for lightbox and download)
- `stats.json` — JSON visitor statistics (total visits, unique visitors, and country breakdown)
- `server.py` — Local Python server that auto-saves `designs.json` and records visitor stats into `stats.json`

## Features

- Two-column masonry grid loading `thumb` images with infinite scroll
- Full-screen lightbox preview loading `full` images, with previous/next buttons, swipe, and keyboard controls (`←` `→` `Esc`)
- Save designs to a **Saved** tab (stored in your browser)
- One-tap download, which opens the image instead if the host blocks direct downloads
- Admin uploader (`admin.html`) supporting drag & drop, clipboard paste (`Ctrl+V`), file browsing, and image URL uploads via ImgBB API v1
- Automatic saving to `designs.json` when running `python server.py`
- Dark theme with the Marcellus heading font embedded in `index.html`

## Run it

Start the local server (automatically saves uploads to `designs.json`):

```bash
python server.py
```

Then visit:
- Gallery: <http://localhost:2424>
- Admin Upload: <http://localhost:2424/admin.html>

## Add and manage designs

1. Start `python server.py` and open `http://localhost:2424/admin.html`.
2. Upload images via drag & drop, clipboard paste (`Ctrl+V`), file picker, or by pasting an image URL.
3. Each upload sends the image to ImgBB API v1 and **auto-saves** an entry to `designs.json` with `id`, `title`, `full`, `thumb`, `w`, and `h`.
4. Edit titles or remove items directly in the preview grid (auto-saved immediately).
5. Refresh `http://localhost:2424` to see the new designs in the gallery.

*(If you open `admin.html` without `server.py`, use the **Save designs.json** or **Download** button to update `designs.json` manually.)*

### `designs.json` format

```json
[
  {
    "id": "abc123",
    "title": "Arabic Vine Mehndi",
    "full": "https://i.ibb.co/example/arabic-vine.jpg",
    "thumb": "https://i.ibb.co/example/arabic-vine-thumb.jpg",
    "w": 1024,
    "h": 1536
  }
]
```

| Field   | Required | Description |
|---------|----------|-------------|
| `id`    | Yes      | Unique ID. Don't change it later, because saved items depend on it. |
| `title` | Yes      | Name of the design |
| `full`  | Yes      | Direct link to the full-size image (lightbox and download) |
| `thumb` | No       | Smaller image URL for the grid (falls back to `full`) |
| `w`, `h`| No       | Image width and height in pixels to prevent layout shift |

> **Security note:** `admin.html` runs entirely in the browser and contains your ImgBB API key. Do not link `admin.html` publicly from `index.html`, and avoid committing it to a public repository if you want to keep your API key private.

## Publish with GitHub Pages

1. Push `index.html`, `designs.json`, and license files to a GitHub repository (keep `admin.html` local if you don't want your ImgBB API key public).
2. Go to **Settings → Pages**.
3. Under **Build and deployment**, choose **Deploy from a branch**.
4. Select your main branch and the `/ (root)` folder, then save.

## License

- The code is released under the [MIT License](LICENSE).
- The embedded **Marcellus** font by Astigmatic is licensed under the [SIL Open Font License 1.1](OFL.txt).
- The design images are **not** covered by the MIT License. Only publish images that you own or have permission to use.
