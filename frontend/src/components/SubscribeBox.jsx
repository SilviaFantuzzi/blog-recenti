import { useState } from "react";
import { toast } from "sonner";
import { subscribe } from "@/lib/api";

export default function SubscribeBox() {
  const [email, setEmail] = useState("");
  const [busy, setBusy] = useState(false);
  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      await subscribe(email);
      toast.success("Thank you! You're subscribed ♡");
      setEmail("");
    } catch {
      toast.error("Please enter a valid email address");
    } finally {
      setBusy(false);
    }
  };
  return (
    <section className="subscribe" data-testid="subscribe-section">
      <h3 className="script-title">Stay in touch!</h3>
      <p>Subscribe to get new posts, ideas and little updates ♡</p>
      <form onSubmit={submit} className="subscribe-form">
        <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Your email address" data-testid="subscribe-email-input" />
        <button className="pill-btn" disabled={busy} data-testid="subscribe-submit-btn">{busy ? "..." : "Subscribe"}</button>
      </form>
    </section>
  );
}
