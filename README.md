# Mehndi Design Gallery

A mobile-friendly, Pinterest-style gallery for browsing, saving and downloading mehndi designs. It is a single HTML file with no frameworks and no build step.

## Features

- Two-column masonry grid with more images loading as you scroll
- Full-screen preview with previous/next buttons, swipe and keyboard controls (`←` `→` `Esc`)
- Save designs to a **Saved** tab (stored in your browser)
- One-tap download, which opens the image instead if the host blocks direct downloads
- Dark theme with the Marcellus heading font embedded in the file

## Run it

Download or clone the project, then open `index.html` in a browser. An internet connection is needed because the images are hosted online.

To test with a local server:

```bash
python3 -m http.server 8000
```

Then visit <http://localhost:8000>.

## Add your own designs

Edit the `SETTINGS` section of the script in `index.html`. Add entries to the `DESIGNS` list:

```js
{ id: "arabic-vine", title: "Arabic Vine Mehndi",
  full: "https://example.com/arabic-vine.jpg",
  thumb: "https://example.com/arabic-vine-small.jpg" }
```

| Field   | Required | Description |
|---------|----------|-------------|
| `id`    | Yes      | Unique name. Don't change it later, because saved items depend on it. |
| `title` | Yes      | Name of the design |
| `full`  | Yes      | Direct link to the large image |
| `thumb` | No       | Smaller image for the grid |

After adding real images, set `DEMO_REPEAT = false` so they don't repeat.

| Setting       | Default | Purpose |
|---------------|---------|---------|
| `DEMO_REPEAT` | `true`  | Repeats the demo images |
| `DATA_URL`    | `""`    | Loads designs from a JSON file or API |
| `PAGE_SIZE`   | `12`    | Images added per scroll |

### Load designs from a JSON file

Set `DATA_URL = "designs.json"` and create that file next to `index.html`:

```json
[
  {
    "id": "arabic-vine",
    "title": "Arabic Vine Mehndi",
    "full": "https://example.com/arabic-vine.jpg"
  }
]
```

This needs a web server. It won't work if you open the file directly.

## Publish with GitHub Pages

1. Push the files to a GitHub repository.
2. Go to **Settings → Pages**.
3. Under **Build and deployment**, choose **Deploy from a branch**.
4. Select your main branch and the `/ (root)` folder, then save.

## License

- The code is released under the [MIT License](LICENSE).
- The embedded **Marcellus** font by Astigmatic is licensed under the [SIL Open Font License 1.1](OFL.txt).
- The design images are **not** covered by the MIT License. Only publish images that you own or have permission to use.
