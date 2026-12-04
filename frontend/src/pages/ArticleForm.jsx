import { useCallback, useState } from "react";
import axios from "axios";
import { useAuth } from "@clerk/react";
import { toast } from "sonner";
import { ImagePlus } from "lucide-react";
import { API, authed } from "@/lib/api";
import { CATEGORIES } from "@/constants/site";
import RichEditor from "@/components/RichEditor";

const empty = { title: "", excerpt: "", content: "", category: "books", cover_image: "", author: "Moonlit Archive", featured: false, location: "" };

export default function ArticleForm({ initial, onSave, onCancel, saving }) {
  const { getToken } = useAuth();
  const [f, setF] = useState(initial ? { ...empty, ...initial } : empty);
  const [uploading, setUploading] = useState(false);
  const set = (k) => (e) => setF((p) => ({ ...p, [k]: e.target.type === "checkbox" ? e.target.checked : e.target.value }));

  const upload = useCallback(async (file) => {
    const fd = new FormData();
    fd.append("file", file);
    const cfg = await authed(getToken);
    return (await axios.post(`${API}/upload`, fd, cfg)).data.url;
  }, [getToken]);

  const uploadCover = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    try {
      const url = await upload(file);
      setF((p) => ({ ...p, cover_image: url }));
      toast.success("Cover uploaded ♡");
    } catch (err) {
      toast.error(err.response?.data?.detail || "Upload failed");
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  const submit = (e, status = "published", opts) => {
    e.preventDefault();
    if (!f.title.trim()) return toast.error("Give your post a title first");
    if (status === "published" && !f.content.replace(/<[^>]+>/g, "").trim() && !f.content.includes("<img")) return toast.error("Write some content first");
    onSave({ ...f, status }, opts);
  };

  return (
    <form className="admin-form" onSubmit={submit} data-testid="admin-article-form">
      <h2 className="serif-title">{initial ? "Edit post" : "New post"} {f.status === "draft" && initial && <span className="draft-badge">Draft</span>}</h2>
      <label>Title<input required value={f.title} onChange={set("title")} data-testid="admin-form-title-input" /></label>
      <div className="form-row">
        <label>Category
          <select value={f.category} onChange={set("category")} data-testid="admin-form-category-select">
            {CATEGORIES.map((c) => <option key={c.slug} value={c.slug}>{c.name}</option>)}
          </select>
        </label>
        <label>Author<input value={f.author} onChange={set("author")} data-testid="admin-form-author-input" /></label>
      </div>
      {f.category === "travel" && (
        <label>Place (city, country) — shows a pin on the Travel map<input value={f.location} onChange={set("location")} placeholder="e.g. Berlin, Germany" data-testid="admin-form-location-input" /></label>
      )}
      <div className="cover-field">
        <span className="field-label">Cover image</span>
        <div className="cover-row">
          <label className="pill-btn ghost upload-btn" data-testid="admin-form-cover-upload-btn">
            <ImagePlus size={16} /> {uploading ? "Uploading…" : "Upload from computer"}
            <input type="file" accept="image/*" hidden onChange={uploadCover} data-testid="admin-form-cover-file-input" />
          </label>
          <input value={f.cover_image} onChange={set("cover_image")} placeholder="…or paste an image link" data-testid="admin-form-image-input" />
        </div>
        {f.cover_image && <img src={f.cover_image} alt="" className="form-preview" data-testid="admin-form-cover-preview" />}
      </div>
      <label>Excerpt (preview text)<textarea rows={2} value={f.excerpt} onChange={set("excerpt")} data-testid="admin-form-excerpt-input" /></label>
      <div>
        <span className="field-label">Content</span>
        <RichEditor value={f.content} onChange={(v) => setF((p) => ({ ...p, content: v }))} upload={upload} />
      </div>
      <label className="check"><input type="checkbox" checked={f.featured} onChange={set("featured")} data-testid="admin-form-featured-checkbox" /> Featured post</label>
      <div className="form-actions">
        <button type="button" className="pill-btn ghost" onClick={onCancel} data-testid="admin-form-cancel-btn">Cancel</button>
        {initial?.status !== "published" && (
          <button type="button" className="pill-btn ghost" disabled={saving || uploading} onClick={(e) => submit(e, "draft", { preview: true })} data-testid="admin-form-preview-btn">
            Save & preview
          </button>
        )}
        <button type="button" className="pill-btn ghost" disabled={saving || uploading} onClick={(e) => submit(e, "draft")} data-testid="admin-form-draft-btn">
          {initial?.status === "published" ? "Unpublish & save as draft" : "Save draft"}
        </button>
        <button className="pill-btn" disabled={saving || uploading} data-testid="admin-form-submit-btn">{saving ? "Saving…" : initial?.status === "published" ? "Update" : "Publish"}</button>
      </div>
    </form>
  );
}
