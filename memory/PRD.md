# Moonlit Archive — PRD
## Original request
"voglio costruire un sito wordpress con più pagine che contengano diversi articoli e ci sia la preview degli articoli più recenti" + recreate user's WP homepage (moonlitarchive.wordpress.com).
## Architecture
React (CRA) + FastAPI + MongoDB. Emergent-managed Clerk auth (email+Google). ADMIN_EMAIL=silviafantuzzi1995@gmail.com.
## Implemented (Nov 2026)
- Home: hero, 4 category tiles, welcome, Latest from the Archive previews (paginated), About, Subscribe
- Category pages /books /cinema /the-writing-room /mind with search; article page /post/:slug with related posts, copy link
- About page; subscribe (stored in db)
- Admin /admin: create/edit/delete posts, subscribers list, users/roles
- Seeded real WP post (Master and Margarita) + 3 sample posts
## Backlog
P1: image upload for covers, rich text editor, comments. P2: tags, search page, dark "moonlit" mode, newsletter emails.
## Iteration 2 (Dec 2026)
- Image upload (Emergent object storage, /api/upload admin, /api/files public), Quill rich editor with inline images
- Night mode toggle (localStorage), reader comments with admin moderation (pending/approved/rejected)
- New category Scientific Curiosities (/scientific-curiosities, slug science) with generated tile
- Desktop nav on a single line (mobile menu below 1100px)
## Backlog
Theme before first paint (no flash), brighter stars, hide comments of deleted posts, drop-cap tweak, "1 posts" plural
## Iteration 3 (Dec 2026)
- Night mode: no flash (inline script in index.html), twinkling star layer
- Global header search (/search, matches title/excerpt/content)
- Deleted posts mark their comments status=deleted (hidden from admin)
- Subscribers: CSV export + copy all emails
- Mobile: sign-in in mobile menu, full-width header search
## Backlog
Search ignoring HTML tags, block moderation of deleted comments, clipboard error handling
## Iteration 4 (Dec 2026)
- Search on plain text (content_text field, backfilled at startup)
- Drafts: status draft/published, admin endpoints /api/admin/articles, quick publish, unpublish; publishing requires content
- Production: https://blog-recenti.emergent.host (republish needed for new changes)
## Iteration 5 (Dec 2026)
- Category tiles replaced with user's images; new categories Travel Journal (/travel-journal, travel) and The Miscellany (/the-miscellany, misc)
- Avatars: sleeping girl in Welcome, looking girl in About; nav single line >=1300px
- Production domain: https://moonlitearchive.com
## Iteration 6 (Dec 2026)
- Share buttons (Instagram via native share/copy, Facebook, WhatsApp, copy), reading progress bar
- Books "My Bookshelf", draft preview /admin/preview/:id, promo video at /promo/moonlit-archive-promo.mp4 (scripts/promo_video.py)
- Notion sync (backend/notion_sync.py, NOTION_CONNECTION_ID): admin tab Notion -> "Copy my blog to Notion" creates page "Moonlit Archive ☾ Blog" + Articles DB (Name, Category, Status, Excerpt, Author, Cover, Featured) and exports posts; "Sync from Notion" imports/updates posts (Notion images re-hosted in object storage). NOT yet run against real Notion (write must be triggered by user, ideally on production).
## Iteration 7 (Dec 2026)
- GitHub articles: content/articles/*.md (frontmatter title/category/status/date/author/cover/excerpt/featured), images in content/articles/images; admin tab "github" -> Sync from GitHub (backend/github_sync.py, env GITHUB_REPO=Ssshilvya/Moonlit-Archive, GITHUB_BRANCH=main, GITHUB_CONNECTION_ID). Matches by github_path, then slug. README with instructions. Export script scripts/export_articles_md.py
- Repo must be created by user via "Save to GitHub" named Moonlit-Archive on main, then made public.
## Iteration 8 (Dec 2026)
- Auto GitHub sync: .emergent/crons.yml every 15 min -> POST /api/cron/github-sync (Bearer WEBHOOK_CRON_SECRET, idempotent via db.cron_runs, background task)
- Owner email (Emergent managed Resend, backend/email_service.py, EMAIL_FROM_NAME, SITE_URL) when sync publishes new posts. Bulk emails to subscribers NOT built (platform guardrail: no bulk/marketing sends) — owner uses CSV/copy emails.
- Berlin travel article: content/articles/welcome-to-berlin-a-city-full-of-history.md (images from SilviaFantuzzi/Berlin-Travel-repo), inserted in preview DB
## Iteration 9 (Dec 2026)
- Instagram link (footer + Berlin post), travel gallery + fullscreen Lightbox (portal), Travel page Leaflet map (pins from article location, Nominatim geocode cached in db.geocache)
- Inline article images open in Lightbox (ArticleBody)
- Itinerary map in travel posts: places auto-extracted from "### Name" + "*Address: ...*" (server extract_places), numbered pins + Directions links
## Iteration 10 (Dec 2026)
- Bundled posts (backend/seed_posts/*.md) auto-inserted on startup; auto-updated when file hash changes and article untouched (db.bundled_seeds)
- Itinerary place photos (img between h3 and Address line)
- Dream Destinations wishlist: db.wishlist (soft delete), admin tab "wishlist", map on Travel page
