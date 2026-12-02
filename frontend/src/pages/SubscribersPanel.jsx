import { toast } from "sonner";
import { Download, Copy } from "lucide-react";
import { formatDate } from "@/constants/site";

export default function SubscribersPanel({ subs }) {
  const exportCsv = () => {
    const rows = [["email", "subscribed_on"], ...subs.map((s) => [s.email, s.created_at?.slice(0, 10) || ""])];
    const csv = rows.map((r) => r.map((v) => `"${String(v).replace(/"/g, '""')}"`).join(",")).join("\n");
    const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
    const a = document.createElement("a");
    a.href = url;
    a.download = `moonlit-subscribers-${new Date().toISOString().slice(0, 10)}.csv`;
    a.click();
    URL.revokeObjectURL(url);
    toast.success("Subscriber list downloaded");
  };
  const copyAll = async () => {
    await navigator.clipboard?.writeText(subs.map((s) => s.email).join(", "));
    toast.success("Emails copied — paste them in the BCC field of your email ♡");
  };

  return (
    <div data-testid="admin-subscribers-list">
      <div className="subs-actions">
        <p className="muted">{subs.length} {subs.length === 1 ? "subscriber" : "subscribers"}</p>
        <button className="icon-btn" onClick={copyAll} disabled={!subs.length} data-testid="subscribers-copy-btn"><Copy size={15} /> Copy all emails</button>
        <button className="icon-btn" onClick={exportCsv} disabled={!subs.length} data-testid="subscribers-export-btn"><Download size={15} /> Export CSV</button>
      </div>
      <div className="admin-table">
        {subs.length === 0 && <p className="muted" style={{ padding: "14px 0" }}>No subscribers yet.</p>}
        {subs.map((s) => (
          <div className="admin-row" key={s.email} data-testid={`subscriber-row-${s.email}`}>
            <span className="admin-row-main">{s.email}</span>
            <span className="meta">{formatDate(s.created_at)}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
