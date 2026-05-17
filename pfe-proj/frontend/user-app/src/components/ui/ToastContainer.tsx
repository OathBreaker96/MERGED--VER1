"use client";

import React, { useEffect } from 'react';
import { usePathname } from 'next/navigation';
import { Bell, ChevronRight, X } from 'lucide-react';
import { AppNotification, useNotifications } from '@/contexts/NotificationContext';

// ---------------------------------------------------------------------------
// Individual toast
// ---------------------------------------------------------------------------
function Toast({
    notification,
    onDismiss,
    onChat,
}: {
    notification: AppNotification;
    onDismiss: () => void;
    onChat?: () => void;
}) {
    // Auto-dismiss after 12 s
    useEffect(() => {
        const t = setTimeout(onDismiss, 12000);
        return () => clearTimeout(t);
    }, [onDismiss]);

    // First line only (rest is disclaimer / detail)
    const headline = notification.text.split('\n')[0];

    return (
        <div className="pointer-events-auto bg-[#1A1A24] border border-[rgba(240,80,49,0.35)] rounded-xl p-3 shadow-2xl w-[300px] toast-slide-in">
            <div className="flex items-start gap-2.5">
                {/* Bell icon */}
                <div className="w-7 h-7 rounded-lg bg-[rgba(240,80,49,0.12)] flex items-center justify-center shrink-0 mt-0.5">
                    <Bell className="w-3.5 h-3.5 text-[#F09831]" />
                </div>

                <div className="flex-1 min-w-0">
                    <p className="text-[12px] text-[#E0E0E0] leading-relaxed line-clamp-2">
                        {headline}
                    </p>
                    {onChat && (
                        <button
                            onClick={() => { onChat(); onDismiss(); }}
                            className="mt-1.5 flex items-center gap-1 text-[11px] text-[#F09831] hover:text-white transition-colors"
                        >
                            Chat about {notification.symbol}
                            <ChevronRight className="w-3 h-3" />
                        </button>
                    )}
                </div>

                {/* Dismiss */}
                <button
                    onClick={onDismiss}
                    className="text-muted hover:text-foreground transition-colors shrink-0 mt-0.5"
                    aria-label="Dismiss"
                >
                    <X className="w-3.5 h-3.5" />
                </button>
            </div>

            {/* Progress bar */}
            <div className="mt-2.5 h-[2px] bg-[rgba(255,255,255,0.07)] rounded-full overflow-hidden">
                <div className="h-full bg-[#F09831] toast-progress" />
            </div>
        </div>
    );
}

// ---------------------------------------------------------------------------
// Container — only visible on /trading
// ---------------------------------------------------------------------------
export default function ToastContainer() {
    const pathname = usePathname();
    const { toasts, dismissToast, openChatWith } = useNotifications();

    if (!pathname?.startsWith('/trading') || toasts.length === 0) return null;

    return (
        <div
            className="fixed top-4 right-4 z-[9999] flex flex-col gap-2 pointer-events-none"
            aria-live="polite"
            aria-label="Market alerts"
        >
            {toasts.map(n => (
                <Toast
                    key={n.id}
                    notification={n}
                    onDismiss={() => dismissToast(n.id)}
                    onChat={n.symbol ? () => openChatWith(n.symbol!) : undefined}
                />
            ))}
        </div>
    );
}
