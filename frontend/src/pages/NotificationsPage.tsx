import { Bell, CheckCheck, Loader2 } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { StatusPill } from "@/components/StatusBadge";
import { nexusService, type NotificationItem } from "@/services/nexusService";

export function NotificationsPage() {
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await nexusService.listNotifications();
      setItems(res.results);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const markRead = async (id: string) => {
    await nexusService.markNotificationRead(id);
    load();
  };

  const markAll = async () => {
    await nexusService.markAllNotificationsRead();
    load();
  };

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-extrabold tracking-tight text-nexus-navy dark:text-white">Notification Centre</h1>
          <p className="mt-0.5 text-xs text-nexus-muted">Real-time operational alerts, orders, shipments, and inventory notices.</p>
        </div>
        <button type="button" onClick={markAll} className="nexus-btn-secondary py-2 text-xs">
          <CheckCheck className="h-4 w-4" /> Mark All Read
        </button>
      </div>

      <div className="nexus-card divide-y divide-slate-100 dark:divide-slate-800">
        {loading ? (
          <div className="py-12 text-center text-xs text-nexus-muted"><Loader2 className="mx-auto mb-2 h-5 w-5 animate-spin text-nexus-indigo" />Loading notifications...</div>
        ) : items.length === 0 ? (
          <div className="py-12 text-center text-xs text-nexus-muted"><Bell className="mx-auto mb-2 h-6 w-6 opacity-40" />No notifications yet.</div>
        ) : (
          items.map((n) => (
            <div key={n.id} className={`flex items-start justify-between gap-4 p-4 ${n.is_read ? "opacity-70" : "bg-indigo-50/30 dark:bg-indigo-500/5"}`}>
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-bold text-nexus-navy dark:text-white">{n.title}</span>
                  <StatusPill label={n.severity} tone={n.severity === "critical" ? "danger" : n.severity === "warning" ? "warning" : "info"} />
                </div>
                <p className="text-xs text-nexus-muted">{n.message}</p>
                <p className="text-[10px] text-slate-400">{n.created_at_display} · {n.category}</p>
              </div>
              {!n.is_read && (
                <button type="button" onClick={() => markRead(n.id)} className="nexus-btn-secondary shrink-0 py-1 text-[11px]">
                  Mark Read
                </button>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  );
}
