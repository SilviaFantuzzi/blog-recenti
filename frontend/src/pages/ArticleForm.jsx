import { useState } from "react";
import { CATEGORIES, toHtml } from "@/constants/site";

const empty = { title: "", excerpt: "", content: "", category: "books", cover_image: "", author: "Moonlit Archive", featured: false };

export default function ArticleForm({ initial, onSave, onCancel, saving }) {
  const [f, setF] = useState(initial ? { ...empty, ...initial } : empty);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.type === "checkbox" ? e.target.checked : e.target.value });
  const submit = (e) => {
    e.preventDefault();
    onSave({ ...f, content: toHtml(f.content) });
  };
  return (
    <form className="admin-form" onSubmit={submit} data-testid="admin-article-form">
      <h2 className="serif-title">{initial ? "Edit post" : "New post"}</h2>
      <label>Title<input required value={f.title} onChange={set("title")} data-testid="admin-form-title-input" /></label>
      <div className="form-row">
        <label>Category
          <select value={f.category} onChange={set("category")} data-testid="admin-form-category-select">
            {CATEGORIES.map((c) => <option key={c.slug} value={c.slug}>{c.name}</option>)}
          </select>
        </label>
        <label>Author<input value={f.author} onChange={set("author")} data-testid="admin-form-author-input" /></label>
      </div>
      <label>Cover image URL<input value={f.cover_image} onChange={set("cover_image")} placeholder="https://…" data-testid="admin-form-image-input" /></label>
      {f.cover_image && <img src={f.cover_image} alt="" className="form-preview" />}
      <label>Excerpt (preview text)<textarea rows={2} value={f.excerpt} onChange={set("excerpt")} data-testid="admin-form-excerpt-input" /></label>
      <label>Content <span className="muted">— write plain text (empty line = new paragraph) or HTML</span>
        <textarea required rows={14} value={f.content} onChange={set("content")} data-testid="admin-form-content-input" />
      </label>
      <label className="check"><input type="checkbox" checked={f.featured} onChange={set("featured")} data-testid="admin-form-featured-checkbox" /> Featured post</label>
      <div className="form-actions">
        <button type="button" className="pill-btn ghost" onClick={onCancel} data-testid="admin-form-cancel-btn">Cancel</button>
        <button className="pill-btn" disabled={saving} data-testid="admin-form-submit-btn">{saving ? "Saving…" : "Publish"}</button>
      </div>
    </form>
  );
}
