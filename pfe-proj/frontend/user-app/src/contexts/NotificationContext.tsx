"use client";

import React, {
    createContext,
    useCallback,
    useContext,
    useEffect,
    useRef,
    useState,
} from 'react';
import { usePathname } from 'next/navigation';
import { useAuth } from './AuthContext';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
const WS_BASE  = API_BASE.replace(/^http/, 'ws');

// ─── Trading alert (from WebSocket) ─────────────────────────────────────────

export interface AppNotification {
    id: string;
    text: string;
    symbol?: string;
    alertType?: string;
    timestamp: Date;
    read: boolean;
}

// ─── Banking notification (from polling) ────────────────────────────────────

export interface BankingNotification {
    id: string;
    type: 'transfer' | 'appointment';
    text: string;
    link: string;           // page to navigate to on click
    timestamp: Date;
    read: boolean;
}

// ─── Context shape ───────────────────────────────────────────────────────────

interface NotificationContextValue {
    // Trading (WebSocket)
    notifications: AppNotification[];
    unreadCount: number;
    toasts: AppNotification[];
    pendingChatQuery: string | null;
    clearPendingChatQuery: () => void;
    openChatWith: (symbol: string) => void;
    markRead: (id: string) => void;
    markAllRead: () => void;
    dismissToast: (id: string) => void;
    clearAll: () => void;

    // Banking (polling)
    bankingNotifications: BankingNotification[];
    unreadBankingCount: number;
    markBankingRead: (id: string) => void;
    markAllBankingRead: () => void;
    clearAllBanking: () => void;
}

const NotificationContext = createContext<NotificationContextValue | null>(null);

// ─── Provider ────────────────────────────────────────────────────────────────

export function NotificationProvider({ children }: { children: React.ReactNode }) {
    const { token } = useAuth();
    const pathname  = usePathname();

    // pathnameRef: read inside WS onmessage without causing reconnect
    const pathnameRef = useRef(pathname);
    useEffect(() => { pathnameRef.current = pathname; }, [pathname]);

    // ── Trading state ──────────────────────────────────────────────────────
    const [notifications, setNotifications]       = useState<AppNotification[]>([]);
    const [toasts, setToasts]                     = useState<AppNotification[]>([]);
    const [pendingChatQuery, setPendingChatQuery] = useState<string | null>(null);

    // ── Banking state ──────────────────────────────────────────────────────
    const [bankingNotifications, setBankingNotifications] = useState<BankingNotification[]>([]);

    // Tracks which transfer/appointment IDs we've already seen to detect new ones
    const seenTransferIds     = useRef<Set<string>>(new Set());
    const seenAppointmentIds  = useRef<Set<string>>(new Set());
    const bankingInitialized  = useRef(false);   // first poll = baseline only

    // ── WebSocket (trading alerts) ────────────────────────────────────────
    useEffect(() => {
        if (!token) return;

        const ws = new WebSocket(
            `${WS_BASE}/trading/ws/alerts?token=${encodeURIComponent(token)}`
        );

        ws.onopen  = () => console.log('[NotificationWS] connected');
        ws.onerror = () => console.warn('[NotificationWS] error');
        ws.onclose = () => console.log('[NotificationWS] closed');

        ws.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data) as {
                    type: string;
                    symbol?: string;
                    message?: string;
                };
                if (data.type === 'PING' || data.type === 'CONNECTED') return;

                const notification: AppNotification = {
                    id: `notif-${Date.now()}-${Math.random().toString(36).slice(2)}`,
                    text: data.message || `Alert: ${data.type} on ${data.symbol}`,
                    symbol: data.symbol,
                    alertType: data.type,
                    timestamp: new Date(),
                    read: false,
                };

                setNotifications(prev => [notification, ...prev].slice(0, 100));

                // Toast only while on /trading
                if (pathnameRef.current?.startsWith('/trading')) {
                    setToasts(prev => [...prev, notification]);
                }
            } catch {
                // ignore malformed messages
            }
        };

        return () => ws.close();
    }, [token]);

    // ── Banking polling ───────────────────────────────────────────────────
    const pollBanking = useCallback(async () => {
        if (!token) return;
        const headers = { Authorization: `Bearer ${token}` };

        try {
            const [trRes, apRes] = await Promise.all([
                fetch(`${API_BASE}/api/user/transfers`, { headers }),
                fetch(`${API_BASE}/api/user/appointments`, { headers }),
            ]);

            const transfers: { id: string | number; toUserName: string; amount: number; createdAt?: string }[]
                = trRes.ok ? await trRes.json() : [];
            const appointments: { id: string | number; branch: string; date: string; time: string; status: string }[]
                = apRes.ok ? await apRes.json() : [];

            const newNotifs: BankingNotification[] = [];

            for (const t of (Array.isArray(transfers) ? transfers : [])) {
                const key = String(t.id);
                if (!seenTransferIds.current.has(key)) {
                    seenTransferIds.current.add(key);
                    if (bankingInitialized.current) {
                        newNotifs.push({
                            id: `bank-${Date.now()}-${Math.random().toString(36).slice(2)}`,
                            type: 'transfer',
                            text: `💸 Transfer to ${t.toUserName} — ${Number(t.amount).toLocaleString()} DZD`,
                            link: '/transfers',
                            timestamp: t.createdAt ? new Date(t.createdAt) : new Date(),
                            read: false,
                        });
                    }
                }
            }

            for (const a of (Array.isArray(appointments) ? appointments : [])) {
                const key = String(a.id);
                if (!seenAppointmentIds.current.has(key)) {
                    seenAppointmentIds.current.add(key);
                    if (bankingInitialized.current && a.status === 'upcoming') {
                        newNotifs.push({
                            id: `bank-${Date.now()}-${Math.random().toString(36).slice(2)}`,
                            type: 'appointment',
                            text: `📅 Appointment at ${a.branch} — ${a.date} at ${a.time}`,
                            link: '/appointments',
                            timestamp: new Date(),
                            read: false,
                        });
                    }
                }
            }

            if (newNotifs.length > 0) {
                setBankingNotifications(prev => [...newNotifs, ...prev].slice(0, 100));
            }

            bankingInitialized.current = true;
        } catch {
            // ignore polling errors silently
        }
    }, [token]);

    useEffect(() => {
        if (!token) return;
        // Small delay so the app is ready before the first poll
        const init     = setTimeout(pollBanking, 2000);
        const interval = setInterval(pollBanking, 30_000);
        return () => {
            clearTimeout(init);
            clearInterval(interval);
            // Reset baseline when user logs out
            bankingInitialized.current = false;
            seenTransferIds.current.clear();
            seenAppointmentIds.current.clear();
        };
    }, [token, pollBanking]);

    // ── Trading actions ───────────────────────────────────────────────────
    const openChatWith = useCallback((symbol: string) => {
        setPendingChatQuery(
            `Tell me about ${symbol} — latest price, trend, and key signals`
        );
    }, []);

    const clearPendingChatQuery = useCallback(() => setPendingChatQuery(null), []);

    const markRead = useCallback((id: string) => {
        setNotifications(prev => prev.map(n => n.id === id ? { ...n, read: true } : n));
    }, []);

    const markAllRead = useCallback(() => {
        setNotifications(prev => prev.map(n => ({ ...n, read: true })));
    }, []);

    const dismissToast = useCallback((id: string) => {
        setToasts(prev => prev.filter(t => t.id !== id));
    }, []);

    const clearAll = useCallback(() => {
        setNotifications([]);
        setToasts([]);
    }, []);

    // ── Banking actions ───────────────────────────────────────────────────
    const markBankingRead = useCallback((id: string) => {
        setBankingNotifications(prev => prev.map(n => n.id === id ? { ...n, read: true } : n));
    }, []);

    const markAllBankingRead = useCallback(() => {
        setBankingNotifications(prev => prev.map(n => ({ ...n, read: true })));
    }, []);

    const clearAllBanking = useCallback(() => {
        setBankingNotifications([]);
    }, []);

    // ── Derived counts ────────────────────────────────────────────────────
    const unreadCount        = notifications.filter(n => !n.read).length;
    const unreadBankingCount = bankingNotifications.filter(n => !n.read).length;

    return (
        <NotificationContext.Provider value={{
            notifications,
            unreadCount,
            toasts,
            pendingChatQuery,
            clearPendingChatQuery,
            openChatWith,
            markRead,
            markAllRead,
            dismissToast,
            clearAll,
            bankingNotifications,
            unreadBankingCount,
            markBankingRead,
            markAllBankingRead,
            clearAllBanking,
        }}>
            {children}
        </NotificationContext.Provider>
    );
}

export function useNotifications() {
    const ctx = useContext(NotificationContext);
    if (!ctx) throw new Error('useNotifications must be used within NotificationProvider');
    return ctx;
}
