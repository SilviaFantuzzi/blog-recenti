import { useEffect, useState } from "react";
import axios from "axios";
import { useAuth } from "@clerk/react";
import { toast } from "sonner";
import { API, authed } from "@/lib/api";

export default function UsersPanel() {
  const { getToken } = useAuth();
  const [data, setData] = useState({ roles: [], users: [] });
  const load = async () => setData((await axios.get(`${API}/users`, await authed(getToken))).data);
  useEffect(() => { load(); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const change = async (uid, role) => {
    try {
      await axios.patch(`${API}/users/${uid}/role`, { role }, await authed(getToken));
      toast.success("Role updated");
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || "Could not change role");
    }
  };

  return (
    <div className="admin-table" data-testid="admin-users-list">
      {data.users.map((u) => (
        <div className="admin-row" key={u.user_id}>
          <span className="admin-row-main">{u.user_id}</span>
          <select value={u.role} onChange={(e) => change(u.user_id, e.target.value)} data-testid={`user-role-select-${u.user_id}`}>
            {data.roles.map((r) => <option key={r} value={r}>{r}</option>)}
          </select>
        </div>
      ))}
    </div>
  );
}
