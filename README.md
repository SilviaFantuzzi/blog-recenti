# Moonlit Archive ☾

*A quiet place for curious minds ♡*

Moonlit Archive is a blog about books, cinema, writing, psychology, science, travel and all the little things that make life fascinating.
Live site: **https://moonlitearchive.com**

## Pages

| Page | Address |
| --- | --- |
| Home (latest posts preview) | `/` |
| Books (with "My Bookshelf") | `/books` |
| Cinema | `/cinema` |
| The Writing Room | `/the-writing-room` |
| Thoughts & Psychology | `/mind` |
| Scientific Curiosities | `/scientific-curiosities` |
| Travel Journal | `/travel-journal` |
| The Miscellany | `/the-miscellany` |
| About | `/about` |
| Search | `/search` |
| Single article | `/post/<slug>` |
| Author dashboard | `/admin` |

## Write or edit articles from GitHub

Every article is a Markdown file in [`content/articles`](content/articles).

1. **New article:** open `content/articles`, click **Add file → Create new file**, name it like `my-new-post.md`
   (the name becomes the web address) and copy the structure of [`_TEMPLATE.md`](content/articles/_TEMPLATE.md).
2. **Edit an article:** open its `.md` file, click the pencil ✎, change it and click **Commit changes**.
3. **Images:** upload them into `content/articles/images` (**Add file → Upload files**) and use them as
   `cover: images/name.jpg` or `![description](images/name.jpg)` in the text.
4. Go to your blog → **Dashboard → github** tab → **Sync from GitHub**. Done ✨

The header between the `---` lines:

| Field | Meaning |
| --- | --- |
| `title` | Title of the post |
| `category` | `books`, `cinema`, `writing`, `mind`, `science`, `travel` or `misc` |
| `status` | `published` (visible) or `draft` (hidden) |
| `date` | Publication date, `YYYY-MM-DD` |
| `author` | Author name |
| `cover` | Cover image (link or `images/...`) |
| `excerpt` | Short preview text for the homepage |
| `featured` | `true` to highlight the post |
| `location` | Only for travel posts: city and country (e.g. `Berlin, Germany`), adds a pin on the Travel map |

Files whose name starts with `_` (like the template) are ignored.

**Travel itinerary map:** in a travel post, write each place as a small title followed by its address, and it appears
as a numbered pin on the article's map:

```markdown
### Café Eule at Gleisdreieckpark

A few words about the place...

*Address: Bülowstraße 69a, Kreuzberg*
```

## Tech

- **Frontend:** React (`frontend/`), editorial design with Cormorant Garamond + Karla, day & starry night mode
- **Backend:** FastAPI + MongoDB (`backend/`)
- **Features:** categories, search, comments with moderation, newsletter sign-up with CSV export, drafts & preview,
  image uploads, rich text editor, sharing buttons, reading progress bar, sync from Notion and from GitHub

---
Stay curious, keep exploring, and never stop collecting stories. ♡
