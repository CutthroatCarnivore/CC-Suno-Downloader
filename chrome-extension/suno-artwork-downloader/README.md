# CC Suno Artwork Downloader 1.1.0

Standalone Manifest V3 extension by CutthroatCarnivore. Adds a small download arrow at the top-right of detected Suno song, album and playlist art. Designed for library, search, discovery, player, profile and collection pages, including dynamically loaded artwork.

## Install

1. Download the [repository ZIP](https://github.com/CutthroatCarnivore/CC-Suno-Downloader/archive/refs/heads/main.zip) or clone the repository.
2. Extract it. Open Chrome's chrome://extensions or Brave's brave://extensions.
3. Enable Developer mode, select Load unpacked, and choose the chrome-extension/suno-artwork-downloader folder.
4. Refresh Suno and click the arrow on the artwork.
5. Files are saved in Suno Artwork/ under the browser's configured download folder, named after the exact song title with underscores between words and version numbers: "Out of Air (Version 2)" saves as Out_of_Air_Version_2.jpeg. Apostrophes and emoji are dropped, decimals in version numbers stay. Duplicate names are automatically renamed; browser prompts and policies still apply.

## Behavior and privacy

Uses rendered artwork URLs, including img srcset, supported backgrounds and video posters. Recognizes Suno CDN image URLs and unwraps Suno Next.js image proxies. Prefers the largest advertised image and checks a known high-resolution variant with an image MIME-confirming HEAD request, falling back to the displayed art on failure. Original resolution is not guaranteed. No recompression by the extension.

No credentials, telemetry, private APIs, audio downloads, external servers or account changes. Downloads start only on a user click. Save only artwork you own or have permission to download, consistent with Suno's terms.

## Tests and limitations

Run: node chrome-extension/suno-artwork-downloader/test.js (Node 18+).

Tests cover source selection, URL validation, filenames, cover heuristics, large-image fallback, syntax and mocked Chrome download calls. Live signed-in Suno layout and completed browser downloads have not been verified. Unrecognized CDN URLs, unusual DOM layouts, artwork under 32 pixels, closed shadow roots and videos without posters may not be detected. The notice indicates browser download acceptance, not transfer completion.

Not affiliated with Suno. MIT under the parent repository license.
