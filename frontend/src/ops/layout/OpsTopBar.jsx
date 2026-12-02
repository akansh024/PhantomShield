import { AlertTriangle, Bell, CheckCheck, CheckCircle2, Clock3, Menu, ShieldAlert, User } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { fetchSessionMe } from "../../api/api";

const ROUTE_LABELS = {
  "/dashboard": "Operations Overview",
  "/dashboard/sessions": "Session Monitoring",
  "/dashboard/forensics": "Forensic Event Stream",
  "/dashboard/analytics": "Behavior Analytics",
  "/dashboard/alerts": "Suspicious Activity Alerts",
};

function resolvePageTitle(pathname) {
  return ROUTE_LABELS[pathname] || "Operations Console";
}

function formatNotifTime(ts) {
  if (!ts) return "Just now";
  const normalized = typeof ts === "string" && !ts.endsWith("Z") && !ts.includes("+") ? `${ts}Z` : ts;
  const d = new Date(normalized);
  return Number.isNaN(d.getTime()) ? "Just now" : d.toLocaleTimeString();
}

export default function OpsTopBar({
  onToggleSidebar,
  autoRefreshEnabled = true,
  onToggleAutoRefresh,
  lastUpdated,
  notifications = [],
  unreadCount = 0,
  readIds = new Set(),
  onMarkAllRead,
  onMarkOneRead,
}) {
  const location = useLocation();
  const navigate = useNavigate();
  const [operator, setOperator] = useState({ name: "Loading...", role: "Analyst" });
  const [notifOpen, setNotifOpen] = useState(false);
  const notifRef = useRef(null);

  const title = useMemo(() => resolvePageTitle(location.pathname), [location.pathname]);
  const updatedLabel = lastUpdated ? new Date(lastUpdated).toLocaleTimeString() : "Awaiting first sync";

  useEffect(() => {
    async function loadIdentity() {
      try {
        const me = await fetchSessionMe();
        const displayName = me.name === "Master Admin" ? "Phantom Commander" : me.name;
        setOperator({ ...me, name: displayName });
      } catch {
        setOperator({ name: "Unknown Op", role: "Offline" });
      }
    }
    loadIdentity();
  }, []);

  useEffect(() => {
    function handleClickOutside(event) {
      if (notifRef.current && !notifRef.current.contains(event.target)) {
        setNotifOpen(false);
      }
    }
    function handleKeyDown(event) {
      if (event.key === "Escape") setNotifOpen(false);
    }
    document.addEventListener("mousedown", handleClickOutside);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("mousedown", handleClickOutside);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, []);

  const hasCritical = notifications.some((n) => n.severity === "critical" && !readIds.has(n.id));

  return (
    <header className="sticky top-0 z-30 border-b border-white/10 bg-[#070b17]/90 backdrop-blur">
      <div className="mx-auto flex h-16 w-full max-w-[1480px] items-center justify-between gap-3 px-4 sm:px-6 lg:px-8">
        <div className="flex min-w-0 items-center gap-3">
          <button
            type="button"
            className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-white/10 text-gray-300 hover:bg-white/5 lg:hidden"
            onClick={onToggleSidebar}
            aria-label="Open navigation menu"
          >
            <Menu size={18} />
          </button>
          <div className="min-w-0">
            <p className="truncate text-sm font-semibold text-white">{title}</p>
            <p className="truncate text-xs text-gray-400">PhantomShield live telemetry control surface</p>
          </div>
        </div>

        <div className="flex items-center gap-3 text-xs sm:gap-4">
          <div className="hidden items-center gap-3 border-r border-white/10 pr-4 lg:flex">
            <div className="text-right">
              <p className="text-[11px] font-bold text-white uppercase tracking-wider">{operator.name}</p>
              <p className="text-[9px] text-cyan-500 font-medium uppercase tracking-[0.1em]">{operator.role}</p>
            </div>
            <div className="h-8 w-8 rounded-lg border border-cyan-500/30 bg-cyan-500/10 flex items-center justify-center text-cyan-400">
              <User size={14} />
            </div>
          </div>

          <span className="hidden items-center gap-1.5 rounded-lg border border-white/10 px-2.5 py-1.5 text-gray-400 sm:inline-flex">
            <Clock3 size={13} />
            {updatedLabel}
          </span>

          <button
            type="button"
            onClick={onToggleAutoRefresh}
            title={autoRefreshEnabled ? "Auto-refresh enabled (every 10s). Click to pause." : "Auto-refresh paused. Click to resume."}
            className={`inline-flex h-9 items-center gap-2 rounded-lg border px-3 font-medium transition-colors cursor-pointer ${
              autoRefreshEnabled
                ? "border-cyan-500/50 bg-cyan-500/15 text-cyan-300 hover:bg-cyan-500/20"
                : "border-white/10 text-gray-400 hover:bg-white/5 hover:text-gray-200"
            }`}
          >
            <span
              className={`h-2 w-2 rounded-full ${
                autoRefreshEnabled ? "bg-emerald-400 animate-pulse" : "bg-gray-500"
              }`}
            />
            Auto {autoRefreshEnabled ? "ON" : "OFF"}
          </button>

          <div className="relative" ref={notifRef}>
            <button
              type="button"
              onClick={() => setNotifOpen((prev) => !prev)}
              aria-label="Open security notifications"
              aria-expanded={notifOpen}
              className={`relative inline-flex h-9 w-9 items-center justify-center rounded-lg border transition-colors cursor-pointer ${
                notifOpen
                  ? "border-cyan-500/50 bg-cyan-500/15 text-cyan-300"
                  : "border-white/10 text-gray-300 hover:bg-white/5"
              }`}
            >
              <Bell size={15} />
              {unreadCount > 0 && (
                <span
                  className={`absolute -top-1 -right-1 flex h-4 min-w-[16px] items-center justify-center rounded-full px-1 text-[9px] font-bold text-white ${
                    hasCritical ? "bg-red-500" : "bg-cyan-500 text-[#070b17]"
                  }`}
                >
                  {unreadCount > 9 ? "9+" : unreadCount}
                </span>
              )}
            </button>

            {notifOpen && (
              <div className="absolute right-0 mt-2 w-80 sm:w-96 rounded-xl border border-white/10 bg-[#0e1426] shadow-2xl shadow-black/60 overflow-hidden z-50">
                <div className="flex items-center justify-between border-b border-white/10 px-4 py-3 bg-white/[0.03]">
                  <div>
                    <p className="text-xs font-bold uppercase tracking-wider text-white">
                      Security Notifications
                    </p>
                    <p className="text-[10px] text-gray-400">
                      {unreadCount} unread alert{unreadCount === 1 ? "" : "s"}
                    </p>
                  </div>
                  {unreadCount > 0 && onMarkAllRead && (
                    <button
                      type="button"
                      onClick={onMarkAllRead}
                      className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-[10px] font-medium text-cyan-400 hover:bg-cyan-500/10 transition-colors cursor-pointer"
                    >
                      <CheckCheck size={12} />
                      Mark all read
                    </button>
                  )}
                </div>

                <div className="max-h-80 overflow-y-auto divide-y divide-white/5">
                  {notifications.length === 0 ? (
                    <div className="px-4 py-8 text-center text-xs text-gray-500">
                      No notifications yet.
                    </div>
                  ) : (
                    notifications.map((item) => {
                      const isUnread = !readIds.has(item.id);
                      const Icon =
                        item.severity === "critical"
                          ? ShieldAlert
                          : item.severity === "warning"
                          ? AlertTriangle
                          : CheckCircle2;
                      const iconColor =
                        item.severity === "critical"
                          ? "text-red-400 bg-red-500/10 border-red-500/20"
                          : item.severity === "warning"
                          ? "text-amber-400 bg-amber-500/10 border-amber-500/20"
                          : "text-emerald-400 bg-emerald-500/10 border-emerald-500/20";

                      return (
                        <button
                          key={item.id}
                          type="button"
                          onClick={() => {
                            onMarkOneRead?.(item.id);
                            setNotifOpen(false);
                            if (item.target) navigate(item.target);
                          }}
                          className={`w-full text-left px-4 py-3 flex items-start gap-3 transition-colors hover:bg-white/[0.04] cursor-pointer ${
                            isUnread ? "bg-cyan-500/[0.04]" : "opacity-75"
                          }`}
                        >
                          <span className={`mt-0.5 rounded-lg border p-1.5 ${iconColor}`}>
                            <Icon size={14} />
                          </span>
                          <div className="min-w-0 flex-1">
                            <div className="flex items-center justify-between gap-2">
                              <p className="truncate text-xs font-semibold text-white">
                                {item.title}
                              </p>
                              {isUnread && (
                                <span className="h-1.5 w-1.5 shrink-0 rounded-full bg-cyan-400" />
                              )}
                            </div>
                            <p className="mt-0.5 text-[11px] leading-relaxed text-gray-400">
                              {item.message}
                            </p>
                            <p className="mt-1 text-[10px] text-gray-500">
                              {formatNotifTime(item.timestamp)}
                            </p>
                          </div>
                        </button>
                      );
                    })
                  )}
                </div>

                <div className="border-t border-white/10 bg-white/[0.02] px-4 py-2.5 flex items-center justify-between">
                  <button
                    type="button"
                    onClick={() => {
                      setNotifOpen(false);
                      navigate("/dashboard/sessions");
                    }}
                    className="text-[11px] font-medium text-cyan-400 hover:text-cyan-300 cursor-pointer"
                  >
                    Inspect Sessions →
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setNotifOpen(false);
                      navigate("/dashboard/alerts");
                    }}
                    className="text-[11px] font-medium text-gray-400 hover:text-white cursor-pointer"
                  >
                    All Alerts
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </header>
  );
}
