import { X } from "lucide-react";
import { useCallback, useEffect, useMemo, useState } from "react";
import { Outlet } from "react-router-dom";

import { adminApi } from "../api/adminApi";
import { dashboardApi } from "../api/dashboardApi";
import OpsSidebar from "./OpsSidebar";
import OpsTopBar from "./OpsTopBar";

export default function OpsDashboardLayout() {
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const [autoRefreshEnabled, setAutoRefreshEnabled] = useState(true);
  const [lastUpdated, setLastUpdated] = useState(null);
  const [notifications, setNotifications] = useState([]);
  const [readIds, setReadIds] = useState(() => new Set());

  const fetchNotifications = useCallback(async () => {
    try {
      const [sessions, attacks] = await Promise.all([
        adminApi.getSessions({ limit: 20 }).catch(() => []),
        dashboardApi.getAttacks().catch(() => null),
      ]);

      const items = [];
      const nowIso = new Date().toISOString();

      if (attacks && Number(attacks.canary_triggers) > 0) {
        items.push({
          id: `canary-${attacks.canary_triggers}`,
          severity: "critical",
          title: "Canary Tripwire Detonated",
          message: `${attacks.canary_triggers} canary endpoint hit(s) detected across active traffic.`,
          timestamp: nowIso,
          target: "/dashboard/sessions",
        });
      }

      if (attacks && Number(attacks.suspicious_routes_hit) > 0) {
        items.push({
          id: `routes-${attacks.suspicious_routes_hit}`,
          severity: "warning",
          title: "Suspicious Route Probing",
          message: `${attacks.suspicious_routes_hit} sensitive/disallowed route probe(s) logged.`,
          timestamp: nowIso,
          target: "/dashboard/forensics",
        });
      }

      if (Array.isArray(sessions)) {
        sessions.forEach((s) => {
          const riskPct = Math.round((Number(s.risk_score) || 0) * 100);
          if (s.routing_state === "DECOY") {
            items.push({
              id: `decoy-${s.session_id}`,
              severity: "critical",
              title: "Session Quarantined to Honeynet",
              message: `Session ${s.session_id.slice(0, 12)} diverted to DECOY (${riskPct}% risk).`,
              timestamp: s.last_activity || nowIso,
              target: "/dashboard/sessions",
            });
          } else if (riskPct >= 60) {
            items.push({
              id: `risk-${s.session_id}-${riskPct}`,
              severity: "warning",
              title: "Elevated Session Risk",
              message: `Session ${s.session_id.slice(0, 12)} reached ${riskPct}% risk threshold.`,
              timestamp: s.last_activity || nowIso,
              target: "/dashboard/sessions",
            });
          }
        });
      }

      if (items.length === 0) {
        items.push({
          id: "system-healthy",
          severity: "info",
          title: "Honeynet & Telemetry Active",
          message: "All endpoints monitored. No active threats or canary triggers detected.",
          timestamp: nowIso,
          target: "/dashboard",
        });
      }

      setNotifications(items.slice(0, 12));
      setLastUpdated(nowIso);
    } catch {
      // Keep existing notifications if polling fails temporarily
    }
  }, []);

  useEffect(() => {
    fetchNotifications();
    if (!autoRefreshEnabled) return undefined;
    const timer = setInterval(fetchNotifications, 10000);
    return () => clearInterval(timer);
  }, [autoRefreshEnabled, fetchNotifications]);

  const unreadCount = useMemo(
    () => notifications.filter((n) => !readIds.has(n.id)).length,
    [notifications, readIds]
  );

  const handleMarkAllRead = useCallback(() => {
    setReadIds(new Set(notifications.map((n) => n.id)));
  }, [notifications]);

  const handleMarkOneRead = useCallback((id) => {
    setReadIds((prev) => {
      const next = new Set(prev);
      next.add(id);
      return next;
    });
  }, []);

  const outletContext = useMemo(
    () => ({
      autoRefreshEnabled,
      lastUpdated,
      reportSync: (ts) => setLastUpdated(ts || new Date().toISOString()),
    }),
    [autoRefreshEnabled, lastUpdated]
  );

  return (
    <div className="h-screen overflow-hidden bg-[#070b17] text-gray-100">
      <div className="flex h-full overflow-hidden">
        <OpsSidebar className="hidden lg:flex" />

        <div className="flex min-w-0 flex-1 flex-col overflow-hidden">
          <OpsTopBar
            onToggleSidebar={() => setMobileNavOpen(true)}
            autoRefreshEnabled={autoRefreshEnabled}
            onToggleAutoRefresh={() => setAutoRefreshEnabled((prev) => !prev)}
            lastUpdated={lastUpdated}
            notifications={notifications}
            unreadCount={unreadCount}
            readIds={readIds}
            onMarkAllRead={handleMarkAllRead}
            onMarkOneRead={handleMarkOneRead}
          />
          <main className="relative flex-1 overflow-y-auto overflow-x-hidden px-4 py-4 sm:px-6 sm:py-6 lg:px-8 lg:py-7 scrollbar-custom">
            <div className="pointer-events-none absolute left-[-10%] top-[-15%] h-[360px] w-[360px] rounded-full bg-cyan-500/10 blur-[120px]" />
            <div className="pointer-events-none absolute bottom-[-18%] right-[-8%] h-[380px] w-[380px] rounded-full bg-red-500/10 blur-[150px]" />
            <div className="relative z-10 mx-auto w-full max-w-[1480px]">
              <Outlet context={outletContext} />
            </div>
          </main>
        </div>
      </div>

      {mobileNavOpen ? (
        <div className="fixed inset-0 z-50 lg:hidden">
          <button
            type="button"
            className="absolute inset-0 bg-black/50"
            onClick={() => setMobileNavOpen(false)}
            aria-label="Close navigation menu"
          />
          <div className="relative h-full w-[84vw] max-w-80">
            <OpsSidebar className="flex h-full" onNavigate={() => setMobileNavOpen(false)} />
            <button
              type="button"
              className="absolute right-3 top-3 inline-flex h-8 w-8 items-center justify-center rounded-md border border-white/20 bg-black/40 text-white"
              onClick={() => setMobileNavOpen(false)}
              aria-label="Close navigation menu"
            >
              <X size={16} />
            </button>
          </div>
        </div>
      ) : null}
    </div>
  );
}
