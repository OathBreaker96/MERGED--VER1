"use client";

import React, { useEffect, useRef, useState } from 'react';
import { Bell, ChevronRight, Trash2 } from 'lucide-react';
import { useRouter, usePathname } from 'next/navigation';
import { useNotifications, AppNotification, BankingNotification } from '@/contexts/NotificationContext';

// ─── Trading panel ────────────────────────────────────────────────────────────

function TradingPanel({
    notifications,
    unreadCount,
    markRead,
    markAllRead,
    clearAll,
    openChatWith,
    onClose,
}: {
    notifications: AppNotification[];
    unreadCount: number;
    markRead: (id: string) => void;
    markAllRead: () => void;
    clearAll: () => void;
    openChatWith: (symbol: string) => void;
    onClose: () => void;
}) {
    const router = useRouter();

    const handleItemClick = (id: string, symbol?: string) => {
        markRead(id);
        if (symbol) {
            router.push('/trading');
            openChatWith(symbol);
        }
        onClose();
    };

    return (
        <>
            {/* Header */}
            <div className="flex items-center justify-between px-4 py-3 border-b border-border-card">
                <div className="flex items-center gap-2">
                    <Bell className="w-4 h-4 text-[#F09831]" />
                    <span className="text-sm font-medium text-foreground">Market Alerts</span>
                    {unreadCount > 0 && (
                        <span className="text-[10px] bg-[#F09831] text-[#0B0B0E] rounded-full px-1.5 py-0.5 font-bold leading-none">
                            {unreadCount} new
                        </span>
                    )}
                </div>
                <div className="flex items-center gap-1">
                    {unreadCount > 0 && (
                        <button
                            onClick={markAllRead}
                            className="text-[11px] text-[#F09831] hover:text-white transition-colors px-2 py-1 rounded"
                        >
                            Mark all read
                        </button>
                    )}
                    {notifications.length > 0 && (
                        <button
                            onClick={() => { clearAll(); onClose(); }}
                            className="p-1.5 rounded-lg text-muted hover:text-foreground hover:bg-[#212128] transition-colors"
                            title="Clear all"
                        >
                            <Trash2 className="w-3.5 h-3.5" />
                        </button>
                    )}
                </div>
            </div>

            {/* List */}
            <div className="max-h-[380px] overflow-y-auto scrollbar-hide">
                {notifications.length === 0 ? (
                    <div className="py-10 flex flex-col items-center gap-2 text-muted">
                        <Bell className="w-8 h-8 opacity-25" />
                        <p className="text-sm">No alerts yet</p>
                        <p className="text-[11px] opacity-50 text-center px-6">
                            Real-time alerts appear here when your watchlist symbols move
                        </p>
                    </div>
                ) : (
                    notifications.map(n => (
                        <button
                            key={n.id}
                            onClick={() => handleItemClick(n.id, n.symbol)}
                            className={`w-full text-left flex items-start gap-3 px-4 py-3 border-b border-border-card hover:bg-[#212128] transition-colors ${
                                !n.read ? 'bg-[rgba(240,152,49,0.04)]' : ''
                            }`}
                        >
                            <div className={`w-2 h-2 rounded-full mt-[5px] shrink-0 transition-colors ${
                                !n.read ? 'bg-[#F09831]' : 'bg-transparent border border-[#444]'
                            }`} />
                            <div className="flex-1 min-w-0">
                                <p className={`text-[12px] leading-relaxed line-clamp-2 ${
                                    !n.read ? 'text-foreground' : 'text-muted'
                                }`}>
                                    {n.text.split('\n')[0]}
                                </p>
                                <div className="flex items-center justify-between mt-1">
                                    <span className="text-[10px] text-muted">
                                        {n.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                                    </span>
                                    {n.symbol && (
                                        <span className="text-[10px] text-[#F09831] flex items-center gap-0.5">
                                            Chat <ChevronRight className="w-2.5 h-2.5" />
                                        </span>
                                    )}
                                </div>
                            </div>
                        </button>
                    ))
                )}
            </div>
        </>
    );
}

// ─── Banking panel ────────────────────────────────────────────────────────────

const BANKING_ICON: Record<string, string> = {
    transfer:    '💸',
    appointment: '📅',
};

function BankingPanel({
    notifications,
    unreadCount,
    markRead,
    markAllRead,
    clearAll,
    onClose,
}: {
    notifications: BankingNotification[];
    unreadCount: number;
    markRead: (id: string) => void;
    markAllRead: () => void;
    clearAll: () => void;
    onClose: () => void;
}) {
    const router = useRouter();

    const handleItemClick = (id: string, link: string) => {
        markRead(id);
        router.push(link);
        onClose();
    };

    return (
        <>
            {/* Header */}
            <div className="flex items-center justify-between px-4 py-3 border-b border-border-card">
                <div className="flex items-center gap-2">
                    <Bell className="w-4 h-4 text-[#F09831]" />
                    <span className="text-sm font-medium text-foreground">Notifications</span>
                    {unreadCount > 0 && (
                        <span className="text-[10px] bg-[#F09831] text-[#0B0B0E] rounded-full px-1.5 py-0.5 font-bold leading-none">
                            {unreadCount} new
                        </span>
                    )}
                </div>
                <div className="flex items-center gap-1">
                    {unreadCount > 0 && (
                        <button
                            onClick={markAllRead}
                            className="text-[11px] text-[#F09831] hover:text-white transition-colors px-2 py-1 rounded"
                        >
                            Mark all read
                        </button>
                    )}
                    {notifications.length > 0 && (
                        <button
                            onClick={() => { clearAll(); onClose(); }}
                            className="p-1.5 rounded-lg text-muted hover:text-foreground hover:bg-[#212128] transition-colors"
                            title="Clear all"
                        >
                            <Trash2 className="w-3.5 h-3.5" />
                        </button>
                    )}
                </div>
            </div>

            {/* List */}
            <div className="max-h-[380px] overflow-y-auto scrollbar-hide">
                {notifications.length === 0 ? (
                    <div className="py-10 flex flex-col items-center gap-2 text-muted">
                        <Bell className="w-8 h-8 opacity-25" />
                        <p className="text-sm">No notifications yet</p>
                        <p className="text-[11px] opacity-50 text-center px-6">
                            New transfers and appointments will appear here
                        </p>
                    </div>
                ) : (
                    notifications.map(n => (
                        <button
                            key={n.id}
                            onClick={() => handleItemClick(n.id, n.link)}
                            className={`w-full text-left flex items-start gap-3 px-4 py-3 border-b border-border-card hover:bg-[#212128] transition-colors ${
                                !n.read ? 'bg-[rgba(240,152,49,0.04)]' : ''
                            }`}
                        >
                            {/* Icon */}
                            <div className="w-7 h-7 rounded-lg bg-[#1A1A24] border border-border-card flex items-center justify-center shrink-0 text-base mt-0.5">
                                {BANKING_ICON[n.type] ?? '🔔'}
                            </div>
                            <div className="flex-1 min-w-0">
                                <p className={`text-[12px] leading-relaxed line-clamp-2 ${
                                    !n.read ? 'text-foreground' : 'text-muted'
                                }`}>
                                    {n.text}
                                </p>
                                <div className="flex items-center justify-between mt-1">
                                    <span className="text-[10px] text-muted">
                                        {n.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                                    </span>
                                    <span className="text-[10px] text-[#F09831] flex items-center gap-0.5">
                                        View <ChevronRight className="w-2.5 h-2.5" />
                                    </span>
                                </div>
                            </div>
                            {!n.read && (
                                <div className="w-2 h-2 rounded-full bg-[#F09831] mt-[5px] shrink-0" />
                            )}
                        </button>
                    ))
                )}
            </div>
        </>
    );
}

// ─── Bell button + dropdown ───────────────────────────────────────────────────

export default function NotificationBell() {
    const {
        notifications,
        unreadCount,
        markRead,
        markAllRead,
        clearAll,
        openChatWith,
        bankingNotifications,
        unreadBankingCount,
        markBankingRead,
        markAllBankingRead,
        clearAllBanking,
    } = useNotifications();

    const [isOpen, setIsOpen] = useState(false);
    const ref      = useRef<HTMLDivElement>(null);
    const pathname = usePathname();

    const isTradingPage   = pathname?.startsWith('/trading') ?? false;
    const badgeCount      = isTradingPage ? unreadCount : unreadBankingCount;

    // Close dropdown when clicking outside
    useEffect(() => {
        const handler = (e: MouseEvent) => {
            if (ref.current && !ref.current.contains(e.target as Node)) {
                setIsOpen(false);
            }
        };
        document.addEventListener('mousedown', handler);
        return () => document.removeEventListener('mousedown', handler);
    }, []);

    return (
        <div className="relative" ref={ref}>
            {/* Bell button */}
            <button
                onClick={() => setIsOpen(v => !v)}
                className="bg-transparent border-none text-muted cursor-pointer relative flex shrink-0 items-center justify-center transition-colors duration-300 hover:text-foreground"
                aria-label="Open notifications"
            >
                <Bell className="w-[22px] h-[22px]" />
                {badgeCount > 0 && (
                    <span className="absolute -top-1 -right-1 min-w-[16px] h-4 bg-[#F09831] text-[#0B0B0E] rounded-full text-[9px] font-bold flex items-center justify-center px-0.5 leading-none">
                        {badgeCount > 9 ? '9+' : badgeCount}
                    </span>
                )}
            </button>

            {/* Dropdown */}
            {isOpen && (
                <div className="absolute right-0 top-[calc(100%+10px)] w-[340px] bg-card border border-border-card rounded-xl shadow-2xl z-50 overflow-hidden">
                    {isTradingPage ? (
                        <TradingPanel
                            notifications={notifications}
                            unreadCount={unreadCount}
                            markRead={markRead}
                            markAllRead={markAllRead}
                            clearAll={clearAll}
                            openChatWith={openChatWith}
                            onClose={() => setIsOpen(false)}
                        />
                    ) : (
                        <BankingPanel
                            notifications={bankingNotifications}
                            unreadCount={unreadBankingCount}
                            markRead={markBankingRead}
                            markAllRead={markAllBankingRead}
                            clearAll={clearAllBanking}
                            onClose={() => setIsOpen(false)}
                        />
                    )}
                </div>
            )}
        </div>
    );
}
