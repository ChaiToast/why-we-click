/** Site-wide facts used in metadata, structured data and copy. */

// Set NEXT_PUBLIC_SITE_URL when building for the web (e.g. https://whyweclick.com),
// so canonical links, the sitemap and social previews point at the real address.
export const SITE_URL = (process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000").replace(/\/$/, "");

export const SITE_NAME = "Why We Click";
export const SITE_TITLE = "Why We Click: the psychology behind MrBeast's views";
export const SITE_DESCRIPTION =
  "Guess which MrBeast video got more views, then see why. A free study of 808 uploads: the title patterns that win, the myths that don't, and the money behind it.";
export const REPO_URL = "https://github.com/ChaiToast/why-we-click";

export const IS_STATIC = process.env.NEXT_PUBLIC_STATIC === "1";

/** Shown when a page's data fails to load. Only the local setup has an API to start. */
export const LOAD_HINT = IS_STATIC
  ? "Refresh the page to try again."
  : "Start the API on port 8000 and refresh.";
