"use client";

import React, { useCallback, useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import {
    Bell, BellOff, Loader2, Plus, Search,
    Settings, Star, Trash2, TrendingDown, TrendingUp, X,
} from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { useNotifications } from '@/contexts/NotificationContext';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

// ─── Types ──────────────────────────────────────────────────────────────────

interface WatchlistItem   { symbol: string; asset_class: string; added_at: string }
interface AlertPref       { symbol: string; enabled: boolean }
interface SnapshotData    { price: number; change_pct: number; name?: string }

// ─── Symbol catalogue ────────────────────────────────────────────────────────

const DISPLAY_NAMES: Record<string, string> = {
    "BTC": "Bitcoin",        "ETH": "Ethereum",       "SOL": "Solana",
    "XRP": "XRP",            "ADA": "Cardano",         "DOGE": "Dogecoin",
    "BNB": "BNB",            "AVAX": "Avalanche",      "LINK": "Chainlink",
    "AAPL": "Apple",         "TSLA": "Tesla",          "MSFT": "Microsoft",
    "NVDA": "NVIDIA",        "AMZN": "Amazon",         "GOOGL": "Alphabet",
    "META": "Meta",          "JPM": "JPMorgan",        "AMD": "AMD",
    "NFLX": "Netflix",       "DIS": "Disney",          "INTC": "Intel",
    "GS": "Goldman Sachs",   "BAC": "Bank of America",
    "EURUSD=X": "EUR/USD",   "GBPUSD=X": "GBP/USD",   "USDJPY=X": "USD/JPY",
    "AUDUSD=X": "AUD/USD",   "USDCAD=X": "USD/CAD",
    "GC=F": "Gold",          "CL=F": "Crude Oil",      "SI=F": "Silver",
    "NG=F": "Natural Gas",
    "^GSPC": "S&P 500",      "^DJI": "Dow Jones",      "^IXIC": "NASDAQ",
    "^FTSE": "FTSE 100",     "^N225": "Nikkei 225",
    "SPY": "S&P 500 ETF",    "QQQ": "NASDAQ ETF",      "GLD": "Gold ETF",
    "^TNX": "10Y Treasury",  "ES=F": "S&P 500 Futures","NQ=F": "NASDAQ Futures",
};

const TV_MAP: Record<string, string> = {
    "BTC": "BINANCE:BTCUSDT",  "ETH": "BINANCE:ETHUSDT",  "SOL": "BINANCE:SOLUSDT",
    "XRP": "BINANCE:XRPUSDT",  "ADA": "BINANCE:ADAUSDT",  "DOGE": "BINANCE:DOGEUSDT",
    "BNB": "BINANCE:BNBUSDT",  "AVAX": "BINANCE:AVAXUSDT","LINK": "BINANCE:LINKUSDT",
    "AAPL": "NASDAQ:AAPL",     "TSLA": "NASDAQ:TSLA",     "MSFT": "NASDAQ:MSFT",
    "NVDA": "NASDAQ:NVDA",     "AMZN": "NASDAQ:AMZN",     "GOOGL": "NASDAQ:GOOGL",
    "META": "NASDAQ:META",     "AMD": "NASDAQ:AMD",        "INTC": "NASDAQ:INTC",
    "NFLX": "NASDAQ:NFLX",     "JPM": "NYSE:JPM",          "GS": "NYSE:GS",
    "BAC": "NYSE:BAC",         "DIS": "NYSE:DIS",
    "EURUSD=X": "FX:EURUSD",   "GBPUSD=X": "FX:GBPUSD",   "USDJPY=X": "FX:USDJPY",
    "AUDUSD=X": "FX:AUDUSD",   "USDCAD=X": "FX:USDCAD",
    "GC=F": "COMEX:GC1!",      "CL=F": "NYMEX:CL1!",      "SI=F": "COMEX:SI1!",
    "NG=F": "NYMEX:NG1!",
    "^GSPC": "FOREXCOM:SPXUSD","^DJI": "DJ:DJI",           "^IXIC": "FOREXCOM:NSXUSD",
    "^FTSE": "SPREADEX:FTSE",  "^N225": "TVC:NI225",
    "SPY": "AMEX:SPY",         "QQQ": "NASDAQ:QQQ",        "GLD": "AMEX:GLD",
    "^TNX": "TVC:TNX",         "ES=F": "CME_MINI:ES1!",    "NQ=F": "CME_MINI:NQ1!",
};

const CLASS_ICON: Record<string, string> = {
    crypto: "₿",  stock: "📈",  forex: "💱",  commodity: "🛢",
    index: "📊",   etf: "📦",    bond: "🏛",   futures: "⚡",
};

const SEARCHABLE = [
    { symbol: "BTC",       name: "Bitcoin",          class: "crypto" },
    { symbol: "ETH",       name: "Ethereum",         class: "crypto" },
    { symbol: "SOL",       name: "Solana",           class: "crypto" },
    { symbol: "XRP",       name: "XRP",              class: "crypto" },
    { symbol: "DOGE",      name: "Dogecoin",         class: "crypto" },
    { symbol: "AVAX",      name: "Avalanche",        class: "crypto" },
    { symbol: "LINK",      name: "Chainlink",        class: "crypto" },
    { symbol: "AAPL",      name: "Apple",            class: "stock"  },
    { symbol: "TSLA",      name: "Tesla",            class: "stock"  },
    { symbol: "NVDA",      name: "NVIDIA",           class: "stock"  },
    { symbol: "MSFT",      name: "Microsoft",        class: "stock"  },
    { symbol: "AMZN",      name: "Amazon",           class: "stock"  },
    { symbol: "GOOGL",     name: "Alphabet",         class: "stock"  },
    { symbol: "META",      name: "Meta",             class: "stock"  },
    { symbol: "JPM",       name: "JPMorgan",         class: "stock"  },
    { symbol: "AMD",       name: "AMD",              class: "stock"  },
    { symbol: "NFLX",      name: "Netflix",          class: "stock"  },
    { symbol: "GS",        name: "Goldman Sachs",    class: "stock"  },
    { symbol: "EURUSD=X",  name: "EUR/USD",          class: "forex"  },
    { symbol: "GBPUSD=X",  name: "GBP/USD",          class: "forex"  },
    { symbol: "USDJPY=X",  name: "USD/JPY",          class: "forex"  },
    { symbol: "GC=F",      name: "Gold",             class: "commodity" },
    { symbol: "CL=F",      name: "Crude Oil",        class: "commodity" },
    { symbol: "SI=F",      name: "Silver",           class: "commodity" },
    { symbol: "NG=F",      name: "Natural Gas",      class: "commodity" },
    { symbol: "^GSPC",     name: "S&P 500",          class: "index"  },
    { symbol: "^IXIC",     name: "NASDAQ Composite", class: "index"  },
    { symbol: "^DJI",      name: "Dow Jones",        class: "index"  },
    { symbol: "^N225",     name: "Nikkei 225",       class: "index"  },
    { symbol: "SPY",       name: "S&P 500 ETF",      class: "etf"    },
    { symbol: "QQQ",       name: "NASDAQ ETF",       class: "etf"    },
    { symbol: "GLD",       name: "Gold ETF",         class: "etf"    },
    { symbol: "^TNX",      name: "10Y Treasury",     class: "bond"   },
    { symbol: "ES=F",      name: "S&P 500 Futures",  class: "futures"},
    { symbol: "NQ=F",      name: "NASDAQ Futures",   class: "futures"},
];

const SUGGESTIONS = [
    { symbol: "BTC",      label: "₿ Bitcoin"      },
    { symbol: "ETH",      label: "⬡ Ethereum"     },
    { symbol: "AAPL",     label: "📈 Apple"        },
    { symbol: "NVDA",     label: "📈 NVIDIA"       },
    { symbol: "EURUSD=X", label: "💱 EUR/USD"      },
    { symbol: "GC=F",     label: "🥇 Gold"         },
    { symbol: "CL=F",     label: "🛢 Oil"          },
    { symbol: "TSLA",     label: "📈 Tesla"        },
];

function displayOf(symbol: string) {
    return DISPLAY_NAMES[symbol] || symbol;
}
function tvOf(symbol: string) {
    return TV_MAP[symbol] || symbol;
}

// ─── Props ───────────────────────────────────────────────────────────────────

interface Props {
    isOpen: boolean;
    count: number;
    onClose: () => void;
    onOpen: () => void;
    onSymbolSelect: (symbol: string, tvSymbol: string) => void;
    onProfileOpen: () => void;
    onCountChange: (count: number) => void;
}

// ─── Component ───────────────────────────────────────────────────────────────

export default function WatchlistDrawer({
    isOpen, count, onClose, onOpen, onSymbolSelect, onProfileOpen, onCountChange,
}: Props) {
    const { token } = useAuth();
    const { openChatWith } = useNotifications();

    const setWatchlistAndNotify = useCallback((updater: WatchlistItem[] | ((prev: WatchlistItem[]) => WatchlistItem[])) => {
        setWatchlistRaw(prev => {
            const next = typeof updater === 'function' ? updater(prev) : updater;
            onCountChange(next.length);
            return next;
        });
    }, [onCountChange]);
    const [watchlist, setWatchlistRaw]  = useState<WatchlistItem[]>([]);
    const setWatchlist = setWatchlistAndNotify;
    const [alertPrefs,  setAlertPrefs]  = useState<AlertPref[]>([]);
    const [snapshots,   setSnapshots]   = useState<Record<string, SnapshotData>>({});
    const [isLoading,   setIsLoading]   = useState(false);
    const [removing,    setRemoving]    = useState<string | null>(null);
    const [togglingPref,setTogglingPref]= useState<string | null>(null);
    const [searchInput, setSearchInput] = useState('');
    const [suggestions, setSuggestions] = useState<typeof SEARCHABLE>([]);
    const [showDropdown,setShowDropdown]= useState(false);
    const [addError,    setAddError]    = useState<string | null>(null);
    const [addingSymbol,setAddingSymbol]= useState<string | null>(null);
    const searchRef = useRef<HTMLInputElement>(null);
    const dropdownRef = useRef<HTMLDivElement>(null);

    // ── Fetch helpers ─────────────────────────────────────────────────────────

    const fetchWatchlist = useCallback(async () => {
        if (!token) return [];
        const r = await fetch(`${API_BASE}/trading/watchlist`, {
            headers: { Authorization: `Bearer ${token}` },
        });
        if (!r.ok) return [];
        return (await r.json()) as WatchlistItem[];
    }, [token]);

    const fetchAlertPrefs = useCallback(async () => {
        if (!token) return [];
        const r = await fetch(`${API_BASE}/trading/alert-preferences`, {
            headers: { Authorization: `Bearer ${token}` },
        });
        if (!r.ok) return [];
        return (await r.json()) as AlertPref[];
    }, [token]);

    const fetchSnapshotsFor = useCallback(async (symbols: string[]) => {
        if (!token || symbols.length === 0) return;
        const results = await Promise.allSettled(
            symbols.map(sym =>
                fetch(`${API_BASE}/trading/snapshot/${encodeURIComponent(sym)}`, {
                    headers: { Authorization: `Bearer ${token}` },
                }).then(r => r.ok ? r.json() : null)
            )
        );
        const next: Record<string, SnapshotData> = {};
        results.forEach((res, i) => {
            if (res.status === 'fulfilled' && res.value) {
                next[symbols[i]] = res.value;
            }
        });
        setSnapshots(prev => ({ ...prev, ...next }));
    }, [token]);

    const fetchAll = useCallback(async () => {
        setIsLoading(true);
        try {
            const [wl, prefs] = await Promise.all([fetchWatchlist(), fetchAlertPrefs()]);
            setWatchlist(wl);
            setAlertPrefs(prefs);
            if (wl.length > 0) fetchSnapshotsFor(wl.map(w => w.symbol));
        } finally {
            setIsLoading(false);
        }
    }, [fetchWatchlist, fetchAlertPrefs, fetchSnapshotsFor]);

    // Load when drawer opens
    useEffect(() => {
        if (isOpen && token) fetchAll();
    }, [isOpen, token, fetchAll]);

    // Auto-refresh snapshots every 30 s while drawer is open
    useEffect(() => {
        if (!isOpen || watchlist.length === 0) return;
        const id = setInterval(() => fetchSnapshotsFor(watchlist.map(w => w.symbol)), 30_000);
        return () => clearInterval(id);
    }, [isOpen, watchlist, fetchSnapshotsFor]);

    // ── Search / autocomplete ──────────────────────────────────────────────────

    const handleSearchInput = (value: string) => {
        setSearchInput(value);
        setAddError(null);
        if (!value.trim()) { setSuggestions([]); setShowDropdown(false); return; }
        const q = value.trim().toUpperCase();
        const matched = SEARCHABLE.filter(s =>
            s.symbol.includes(q) ||
            s.name.toUpperCase().includes(q)
        ).slice(0, 6);
        setSuggestions(matched);
        setShowDropdown(matched.length > 0);
    };

    // Close dropdown on outside click
    useEffect(() => {
        const handler = (e: MouseEvent) => {
            if (dropdownRef.current && !dropdownRef.current.contains(e.target as Node)) {
                setShowDropdown(false);
            }
        };
        document.addEventListener('mousedown', handler);
        return () => document.removeEventListener('mousedown', handler);
    }, []);

    // ── Add symbol ────────────────────────────────────────────────────────────

    const addSymbol = useCallback(async (rawSymbol: string) => {
        if (!token || !rawSymbol.trim()) return;

        // Match against known list — try symbol or name
        const q = rawSymbol.trim().toUpperCase();
        const found = SEARCHABLE.find(
            s => s.symbol === q || s.name.toUpperCase() === q
        );
        if (!found) {
            setAddError(`"${rawSymbol}" not recognised. Try a ticker like BTC, AAPL or EUR/USD.`);
            return;
        }
        if (watchlist.some(w => w.symbol === found.symbol)) {
            setAddError(`${displayOf(found.symbol)} is already in your watchlist.`);
            return;
        }

        setAddingSymbol(found.symbol);
        setShowDropdown(false);
        try {
            const r = await fetch(`${API_BASE}/trading/watchlist`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
                body: JSON.stringify({ symbol: found.symbol, asset_class: found.class }),
            });
            if (!r.ok) {
                const err = await r.json().catch(() => ({})) as { detail?: string };
                setAddError(err.detail || 'Failed to add symbol.');
                return;
            }
            const newItem: WatchlistItem = { symbol: found.symbol, asset_class: found.class, added_at: new Date().toISOString() };
            setWatchlist(prev => [...prev, newItem]);
            setSearchInput('');
            setSuggestions([]);
            fetchSnapshotsFor([found.symbol]);
        } finally {
            setAddingSymbol(null);
        }
    }, [token, watchlist, fetchSnapshotsFor]);

    const handleSearchKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
        if (e.key === 'Enter') {
            if (suggestions.length > 0) {
                addSymbol(suggestions[0].symbol);
            } else {
                addSymbol(searchInput);
            }
        }
        if (e.key === 'Escape') setShowDropdown(false);
    };

    // ── Remove from watchlist ────────────────────────────────────────────────

    const removeSymbol = useCallback(async (symbol: string) => {
        if (!token) return;
        setRemoving(symbol);
        try {
            await fetch(`${API_BASE}/trading/watchlist/${encodeURIComponent(symbol)}`, {
                method: 'DELETE',
                headers: { Authorization: `Bearer ${token}` },
            });
            setWatchlist(prev => prev.filter(w => w.symbol !== symbol));
            setSnapshots(prev => { const n = { ...prev }; delete n[symbol]; return n; });
            // keep alert prefs
        } finally {
            setRemoving(null);
        }
    }, [token]);

    // ── Alert preference ─────────────────────────────────────────────────────

    const isAlertEnabled = (symbol: string): boolean => {
        const pref = alertPrefs.find(p => p.symbol === symbol);
        return pref ? pref.enabled : true; // default = enabled
    };

    const hasPref = (symbol: string): boolean =>
        alertPrefs.some(p => p.symbol === symbol);

    const toggleAlert = useCallback(async (symbol: string) => {
        if (!token) return;
        setTogglingPref(symbol);
        const current = isAlertEnabled(symbol);
        const newVal = !current;
        try {
            await fetch(`${API_BASE}/trading/alert-preferences`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
                body: JSON.stringify({ symbol, enabled: newVal }),
            });
            setAlertPrefs(prev => {
                const filtered = prev.filter(p => p.symbol !== symbol);
                return [...filtered, { symbol, enabled: newVal }];
            });
        } finally {
            setTogglingPref(null);
        }
    }, [token, alertPrefs]);

    const deleteAlertPref = useCallback(async (symbol: string) => {
        if (!token) return;
        await fetch(`${API_BASE}/trading/alert-preferences/${encodeURIComponent(symbol)}`, {
            method: 'DELETE',
            headers: { Authorization: `Bearer ${token}` },
        });
        setAlertPrefs(prev => prev.filter(p => p.symbol !== symbol));
    }, [token]);

    // ── Symbol click ──────────────────────────────────────────────────────────

    const handleSymbolClick = (symbol: string) => {
        onSymbolSelect(symbol, tvOf(symbol));
        openChatWith(symbol);
        onClose();
    };

    // ─────────────────────────────────────────────────────────────────────────

    return createPortal(
        <>
            {/* ── Backdrop ── */}
            {isOpen && (
                <div
                    className="fixed inset-0 bg-black/50 z-40 backdrop-blur-[2px]"
                    onClick={onClose}
                />
            )}

            {/* ── Drawer ── */}
            <div
                className={`fixed right-0 top-0 h-full w-[370px] bg-card border-l border-border-card z-50 flex flex-col
                    transition-transform duration-300 ease-[cubic-bezier(0.22,1,0.36,1)]
                    ${isOpen ? 'translate-x-0' : 'translate-x-full'}`}
            >
                {/* Header */}
                <div className="flex items-center justify-between px-5 py-4 border-b border-border-card shrink-0 bg-[rgba(240,152,49,0.04)]">
                    <div className="flex items-center gap-2.5">
                        <Star className="w-4 h-4 text-[#F09831]" fill="#F09831" />
                        <span className="font-semibold text-[15px] text-foreground">Watchlist</span>
                        {watchlist.length > 0 && (
                            <span className="text-[11px] bg-[rgba(240,152,49,0.15)] text-[#F09831] rounded-full px-2 py-0.5 font-medium">
                                {watchlist.length}
                            </span>
                        )}
                    </div>
                    <div className="flex items-center gap-1">
                        <button
                            onClick={onProfileOpen}
                            className="w-8 h-8 rounded-lg flex items-center justify-center text-muted hover:text-foreground hover:bg-[#212128] transition-colors"
                            title="Trading settings"
                        >
                            <Settings className="w-4 h-4" />
                        </button>
                        <button
                            onClick={onClose}
                            className="w-8 h-8 rounded-lg flex items-center justify-center text-muted hover:text-foreground hover:bg-[#212128] transition-colors"
                        >
                            <X className="w-4 h-4" />
                        </button>
                    </div>
                </div>

                {/* Search / Add */}
                <div className="px-4 pt-4 pb-2 shrink-0" ref={dropdownRef}>
                    <div className="relative">
                        <div className="flex items-center gap-2 bg-[#0F0F18] border border-border-card rounded-xl px-3 py-2.5 focus-within:border-[#F09831] transition-colors">
                            <Search className="w-4 h-4 text-muted shrink-0" />
                            <input
                                ref={searchRef}
                                type="text"
                                value={searchInput}
                                onChange={e => handleSearchInput(e.target.value)}
                                onKeyDown={handleSearchKeyDown}
                                onFocus={() => suggestions.length > 0 && setShowDropdown(true)}
                                placeholder="Add symbol… BTC, AAPL, EUR/USD"
                                className="flex-1 bg-transparent text-sm text-foreground placeholder:text-muted outline-none"
                            />
                            {addingSymbol ? (
                                <Loader2 className="w-4 h-4 text-[#F09831] animate-spin shrink-0" />
                            ) : searchInput && (
                                <button
                                    onClick={() => addSymbol(searchInput)}
                                    className="w-6 h-6 rounded-md bg-[#F09831] text-[#0B0B0E] flex items-center justify-center shrink-0 hover:bg-white transition-colors"
                                >
                                    <Plus className="w-3.5 h-3.5" />
                                </button>
                            )}
                        </div>

                        {/* Autocomplete dropdown */}
                        {showDropdown && (
                            <div className="absolute top-full left-0 right-0 mt-1 bg-card border border-border-card rounded-xl overflow-hidden shadow-2xl z-10">
                                {suggestions.map(s => (
                                    <button
                                        key={s.symbol}
                                        onClick={() => addSymbol(s.symbol)}
                                        className="w-full flex items-center gap-3 px-4 py-2.5 hover:bg-[#212128] transition-colors text-left"
                                    >
                                        <span className="text-base w-5 text-center">{CLASS_ICON[s.class] || '●'}</span>
                                        <div className="flex-1 min-w-0">
                                            <span className="text-[13px] font-medium text-foreground">{s.name}</span>
                                            <span className="text-[11px] text-muted ml-2">{s.symbol}</span>
                                        </div>
                                        <span className="text-[10px] text-muted uppercase">{s.class}</span>
                                    </button>
                                ))}
                            </div>
                        )}
                    </div>

                    {/* Error */}
                    {addError && (
                        <p className="text-[11px] text-[#EF4444] mt-1.5 px-1">{addError}</p>
                    )}
                </div>

                {/* Content */}
                <div className="flex-1 overflow-y-auto scrollbar-hide px-4 pb-4">
                    {isLoading ? (
                        <div className="flex items-center justify-center py-12 text-muted gap-2">
                            <Loader2 className="w-4 h-4 animate-spin text-[#F09831]" />
                            <span className="text-sm">Loading watchlist…</span>
                        </div>
                    ) : watchlist.length === 0 ? (
                        /* Empty state */
                        <div className="flex flex-col items-center gap-4 py-10">
                            <div className="w-14 h-14 rounded-2xl bg-[rgba(240,152,49,0.08)] flex items-center justify-center">
                                <Star className="w-7 h-7 text-[#F09831] opacity-60" />
                            </div>
                            <div className="text-center">
                                <p className="text-sm font-medium text-foreground">Your watchlist is empty</p>
                                <p className="text-[12px] text-muted mt-1">
                                    Track assets to get personal alerts &amp; quick analysis
                                </p>
                            </div>
                            {/* Suggestion chips */}
                            <div className="flex flex-wrap gap-2 justify-center mt-1">
                                {SUGGESTIONS.map(s => (
                                    <button
                                        key={s.symbol}
                                        onClick={() => addSymbol(s.symbol)}
                                        className="text-[12px] px-3 py-1.5 rounded-full bg-[#0F0F18] border border-border-card text-muted hover:text-foreground hover:border-[#F09831] transition-all"
                                    >
                                        {s.label}
                                    </button>
                                ))}
                            </div>
                        </div>
                    ) : (
                        /* Watchlist rows */
                        <div className="flex flex-col gap-2 pt-1">
                            {watchlist.map(item => {
                                const snap    = snapshots[item.symbol];
                                const enabled = isAlertEnabled(item.symbol);
                                const pref    = hasPref(item.symbol);
                                const up      = snap ? snap.change_pct >= 0 : null;
                                const toggling = togglingPref === item.symbol;
                                const rem     = removing === item.symbol;

                                return (
                                    <div
                                        key={item.symbol}
                                        className="group bg-[#0F0F18] border border-border-card rounded-xl px-3.5 py-3 hover:border-[rgba(240,152,49,0.3)] transition-colors"
                                    >
                                        {/* Top row: symbol info + price */}
                                        <div className="flex items-start justify-between gap-2">
                                            {/* Left: icon + names (clickable) */}
                                            <button
                                                onClick={() => handleSymbolClick(item.symbol)}
                                                className="flex items-center gap-2.5 min-w-0 flex-1 text-left hover:opacity-80 transition-opacity"
                                                title="Open chart &amp; ask MarketMind"
                                            >
                                                <span className="text-lg w-6 text-center shrink-0">
                                                    {CLASS_ICON[item.asset_class] || '●'}
                                                </span>
                                                <div className="min-w-0">
                                                    <p className="text-[13px] font-semibold text-foreground truncate">
                                                        {displayOf(item.symbol)}
                                                    </p>
                                                    <p className="text-[11px] text-muted">{item.symbol}</p>
                                                </div>
                                            </button>

                                            {/* Right: price + change */}
                                            <div className="text-right shrink-0">
                                                {snap ? (
                                                    <>
                                                        <p className="text-[13px] font-semibold text-foreground">
                                                            ${snap.price < 1
                                                                ? snap.price.toFixed(5)
                                                                : snap.price < 1000
                                                                    ? snap.price.toFixed(2)
                                                                    : snap.price.toLocaleString('en-US', { maximumFractionDigits: 0 })}
                                                        </p>
                                                        <div className={`flex items-center gap-0.5 justify-end text-[11px] font-medium ${up ? 'text-[#22C55E]' : 'text-[#EF4444]'}`}>
                                                            {up
                                                                ? <TrendingUp className="w-3 h-3" />
                                                                : <TrendingDown className="w-3 h-3" />}
                                                            {up ? '+' : ''}{snap.change_pct.toFixed(2)}%
                                                        </div>
                                                    </>
                                                ) : (
                                                    <p className="text-[11px] text-muted">Loading…</p>
                                                )}
                                            </div>
                                        </div>

                                        {/* Bottom row: alert toggle + delete */}
                                        <div className="flex items-center justify-between mt-2.5 pt-2.5 border-t border-border-card">
                                            {/* Alert toggle */}
                                            <div className="flex items-center gap-2">
                                                <button
                                                    onClick={() => toggleAlert(item.symbol)}
                                                    disabled={toggling}
                                                    className={`flex items-center gap-1.5 text-[11px] px-2.5 py-1 rounded-full border transition-all ${
                                                        enabled
                                                            ? 'bg-[rgba(240,152,49,0.1)] border-[rgba(240,152,49,0.3)] text-[#F09831]'
                                                            : 'bg-[#212128] border-border-card text-muted'
                                                    } ${toggling ? 'opacity-50' : 'hover:opacity-80'}`}
                                                    title={enabled ? 'Alerts on — click to mute' : 'Alerts muted — click to enable'}
                                                >
                                                    {toggling
                                                        ? <Loader2 className="w-3 h-3 animate-spin" />
                                                        : enabled
                                                            ? <Bell className="w-3 h-3" />
                                                            : <BellOff className="w-3 h-3" />}
                                                    {enabled ? 'Alerts on' : 'Muted'}
                                                </button>

                                                {/* Reset pref (only when explicit pref exists) */}
                                                {pref && (
                                                    <button
                                                        onClick={() => deleteAlertPref(item.symbol)}
                                                        className="text-[10px] text-muted hover:text-[#F09831] transition-colors px-1"
                                                        title="Reset to default"
                                                    >
                                                        reset
                                                    </button>
                                                )}
                                            </div>

                                            {/* Remove from watchlist */}
                                            <button
                                                onClick={() => removeSymbol(item.symbol)}
                                                disabled={rem}
                                                className="w-6 h-6 rounded-lg flex items-center justify-center text-muted hover:text-[#EF4444] hover:bg-[rgba(239,68,68,0.1)] transition-all opacity-0 group-hover:opacity-100"
                                                title="Remove from watchlist"
                                            >
                                                {rem
                                                    ? <Loader2 className="w-3 h-3 animate-spin" />
                                                    : <Trash2 className="w-3 h-3" />}
                                            </button>
                                        </div>
                                    </div>
                                );
                            })}
                        </div>
                    )}
                </div>

                {/* Footer note */}
                <div className="px-5 py-3 border-t border-border-card shrink-0">
                    <p className="text-[10px] text-muted leading-relaxed">
                        Alerts fire when your watched assets trigger RSI, MACD, price or volume conditions.
                        Click any symbol to open its chart and ask MarketMind.
                    </p>
                </div>
            </div>
        </>,
        document.body
    );
}
