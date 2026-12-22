# TANGEN · Tribal Rug Collection

The TANGEN website, a static site (Cloudflare Pages project: tangen-site; earlier on Netlify).

- The host deploys from the `main` branch. There is no build command, and the publish directory is the repository root.
- `index.html` holds the whole site: layout, styles, the map, and the rug list (the `ITEMS` list in the DATA section of the script).
- `images/<code>/1.webp, 2.webp …` are each rug's photos in display order: front overview, front details, back overview, back details. `images/<code>/thumb.webp` is its thumbnail.
- The Inquire form posts to Web3Forms, which emails each inquiry. The access key is in `index.html`.
- `build_netlify.py` rebuilt this site from the earlier single-file version. It is kept for reference and isn't needed to deploy.

## Adding a rug
1. Add its WebP photos as `images/<code>/1.webp …` and `images/<code>/thumb.webp`.
2. In `index.html`, add `const IMG_<CODE>=["images/<code>/1.webp", …];` and `const THUMB_<CODE>="images/<code>/thumb.webp";`, then the rug's entry in `ITEMS`.
3. Commit to `main`. The host publishes it automatically.

## SEO build
After any change to `index.html` or a rug's photos, run `python3 seo_build.py`. It regenerates the
per-rug pages in `rugs/`, each rug's `images/<SKU>/og.jpg` preview, the crawlable list and structured data
in `index.html`, `sitemap.xml` and `robots.txt`. Never edit files in `rugs/` by hand.
