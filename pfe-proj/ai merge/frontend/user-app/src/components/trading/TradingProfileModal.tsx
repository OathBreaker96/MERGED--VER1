"use client";

import React, { useCallback, useEffect, useState } from 'react';
import { Check, Loader2, Settings, X } from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

// ─── Types ───────────────────────────────────────────────────────────────────

interface Profile {
    risk_level:       'conservative' | 'moderate' | 'aggressive';
    preferred_assets: string[];
    language:         'en' | 'fr' | 'ar';
}

// ─── Constants ────────────────────────────────────────────────────────────────

const RISK_OPTIONS = [
    {
        value: 'conservative',
        label: 'Conservative',
        desc:  'Prefer stability & low risk',
        color: 'text-[#22C55E]',
        activeBg: 'bg-[rgba(34,197,94,0.12)] border-[rgba(34,197,94,0.4)]',
    },
    {
        value: 'moderate',
        label: 'Moderate',
        desc:  'Balanced risk & reward',
        color: 'text-[#F09831]',
        activeBg: 'bg-[rgba(240,152,49,0.12)] border-[rgba(240,152,49,0.4)]',
    },
    {
        value: 'aggressive',
        label: 'Aggressive',
        desc:  'High risk, high potential',
        color: 'text-[#EF4444]',
        activeBg: 'bg-[rgba(239,68,68,0.12)] border-[rgba(239,68,68,0.4)]',
    },
] as const;

const ASSET_OPTIONS = [
    { value: 'crypto',     label: '₿ Crypto'     },
    { value: 'stocks',     label: '📈 Stocks'     },
    { value: 'forex',      label: '💱 Forex'      },
    { value: 'commodities',label: '🛢 Commodities'},
    { value: 'etf',        label: '📦 ETFs'       },
    { value: 'index',      label: '📊 Indices'    },
    { value: 'bonds',      label: '🏛 Bonds'      },
    { value: 'futures',    label: '⚡ Futures'    },
    { value: 'cfd',        label: '📉 CFDs'       },
    { value: 'options',    label: '🔀 Options'    },
];

const LANG_OPTIONS = [
    { value: 'en', flag: '🇬🇧', label: 'English'  },
    { value: 'fr', flag: '🇫🇷', label: 'Français' },
    { value: 'ar', flag: '🇸🇦', label: 'عربي'     },
] as const;

// ─── Component ───────────────────────────────────────────────────────────────

interface Props {
    isOpen:  boolean;
    onClose: () => void;
}

export default function TradingProfileModal({ isOpen, onClose }: Props) {
    const { token } = useAuth();

    const [risk,    setRisk]   = useState<Profile['risk_level']>('moderate');
    const [assets,  setAssets] = useState<string[]>([]);
    const [lang,    setLang]   = useState<Profile['language']>('en');
    const [loading, setLoading]= useState(false);
    const [saving,  setSaving] = useState(false);
    const [saved,   setSaved]  = useState(false);

    // Fetch current profile on open
    const fetchProfile = useCallback(async () => {
        if (!token) return;
        setLoading(true);
        try {
            const r = await fetch(`${API_BASE}/trading/profile`, {
                headers: { Authorization: `Bearer ${token}` },
            });
            if (!r.ok) return;
            const p = await r.json() as Profile;
            setRisk(p.risk_level);
            setAssets(p.preferred_assets || []);
            setLang(p.language || 'en');
        } finally {
            setLoading(false);
        }
    }, [token]);

    useEffect(() => {
        if (isOpen) { fetchProfile(); setSaved(false); }
    }, [isOpen, fetchProfile]);

    // Toggle an asset in the multi-select
    const toggleAsset = (v: string) => {
        setAssets(prev =>
            prev.includes(v) ? prev.filter(a => a !== v) : [...prev, v]
        );
    };

    // Save
    const handleSave = async () => {
        if (!token || saving) return;
        setSaving(true);
        try {
            await fetch(`${API_BASE}/trading/profile`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
                body: JSON.stringify({ risk_level: risk, preferred_assets: assets, language: lang }),
            });
            setSaved(true);
            setTimeout(() => { setSaved(false); onClose(); }, 900);
        } finally {
            setSaving(false);
        }
    };

    // Close on Escape
    useEffect(() => {
        if (!isOpen) return;
        const handler = (e: KeyboardEvent) => { if (e.key === 'Escape') onClose(); };
        window.addEventListener('keydown', handler);
        return () => window.removeEventListener('keydown', handler);
    }, [isOpen, onClose]);

    if (!isOpen) return null;

    return (
        <>
            {/* Backdrop */}
            <div
                className="fixed inset-0 bg-black/60 z-[60] backdrop-blur-[3px]"
                onClick={onClose}
            />

            {/* Modal */}
            <div className="fixed left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 z-[70] w-[480px] max-w-[95vw] bg-card border border-border-card rounded-2xl shadow-2xl overflow-hidden">

                {/* Header */}
                <div className="flex items-center justify-between px-6 py-4 border-b border-border-card bg-[rgba(240,152,49,0.04)]">
                    <div className="flex items-center gap-2.5">
                        <Settings className="w-4 h-4 text-[#F09831]" />
                        <h2 className="font-semibold text-[15px] text-foreground">Trading Preferences</h2>
                    </div>
                    <button
                        onClick={onClose}
                        className="w-8 h-8 rounded-lg flex items-center justify-center text-muted hover:text-foreground hover:bg-[#212128] transition-colors"
                    >
                        <X className="w-4 h-4" />
                    </button>
                </div>

                {loading ? (
                    <div className="flex items-center justify-center py-16 text-muted gap-2">
                        <Loader2 className="w-5 h-5 animate-spin text-[#F09831]" />
                        <span className="text-sm">Loading…</span>
                    </div>
                ) : (
                    <div className="px-6 py-5 flex flex-col gap-6">

                        {/* ── Risk Level ── */}
                        <section>
                            <h3 className="text-[12px] font-semibold text-muted uppercase tracking-wider mb-3">
                                Risk Tolerance
                            </h3>
                            <div className="grid grid-cols-3 gap-2">
                                {RISK_OPTIONS.map(opt => {
                                    const active = risk === opt.value;
                                    return (
                                        <button
                                            key={opt.value}
                                            onClick={() => setRisk(opt.value)}
                                            className={`px-3 py-3 rounded-xl border text-left transition-all ${
                                                active
                                                    ? opt.activeBg
                                                    : 'bg-[#0F0F18] border-border-card hover:border-[rgba(240,152,49,0.3)]'
                                            }`}
                                        >
                                            <p className={`text-[13px] font-semibold ${active ? opt.color : 'text-foreground'}`}>
                                                {opt.label}
                                            </p>
                                            <p className="text-[10px] text-muted mt-0.5 leading-snug">
                                                {opt.desc}
                                            </p>
                                        </button>
                                    );
                                })}
                            </div>
                        </section>

                        {/* ── Preferred Assets ── */}
                        <section>
                            <div className="flex items-center justify-between mb-3">
                                <h3 className="text-[12px] font-semibold text-muted uppercase tracking-wider">
                                    Preferred Assets
                                </h3>
                                {assets.length > 0 && (
                                    <button
                                        onClick={() => setAssets([])}
                                        className="text-[11px] text-muted hover:text-[#F09831] transition-colors"
                                    >
                                        Clear all
                                    </button>
                                )}
                            </div>
                            <p className="text-[11px] text-muted mb-3">
                                MarketMind will prioritise these asset classes in analysis. Leave empty for all markets.
                            </p>
                            <div className="flex flex-wrap gap-2">
                                {ASSET_OPTIONS.map(opt => {
                                    const active = assets.includes(opt.value);
                                    return (
                                        <button
                                            key={opt.value}
                                            onClick={() => toggleAsset(opt.value)}
                                            className={`flex items-center gap-1.5 text-[12px] px-3 py-1.5 rounded-full border transition-all ${
                                                active
                                                    ? 'bg-[rgba(240,152,49,0.12)] border-[rgba(240,152,49,0.4)] text-[#F09831]'
                                                    : 'bg-[#0F0F18] border-border-card text-muted hover:border-[rgba(240,152,49,0.3)] hover:text-foreground'
                                            }`}
                                        >
                                            {active && <Check className="w-3 h-3 shrink-0" />}
                                            {opt.label}
                                        </button>
                                    );
                                })}
                            </div>
                        </section>

                        {/* ── Language ── */}
                        <section>
                            <h3 className="text-[12px] font-semibold text-muted uppercase tracking-wider mb-3">
                                Analysis Language
                            </h3>
                            <div className="flex gap-2">
                                {LANG_OPTIONS.map(opt => {
                                    const active = lang === opt.value;
                                    return (
                                        <button
                                            key={opt.value}
                                            onClick={() => setLang(opt.value)}
                                            className={`flex items-center gap-2 px-4 py-2.5 rounded-xl border text-[13px] transition-all ${
                                                active
                                                    ? 'bg-[rgba(240,152,49,0.12)] border-[rgba(240,152,49,0.4)] text-[#F09831] font-medium'
                                                    : 'bg-[#0F0F18] border-border-card text-muted hover:border-[rgba(240,152,49,0.3)] hover:text-foreground'
                                            }`}
                                        >
                                            <span className="text-base">{opt.flag}</span>
                                            {opt.label}
                                        </button>
                                    );
                                })}
                            </div>
                        </section>

                        {/* ── Actions ── */}
                        <div className="flex items-center justify-end gap-3 pt-2 border-t border-border-card">
                            <button
                                onClick={onClose}
                                className="px-4 py-2 text-sm text-muted hover:text-foreground transition-colors"
                            >
                                Cancel
                            </button>
                            <button
                                onClick={handleSave}
                                disabled={saving || saved}
                                className={`flex items-center gap-2 px-5 py-2 rounded-xl text-sm font-medium transition-all ${
                                    saved
                                        ? 'bg-[#22C55E] text-white'
                                        : 'bg-[#F09831] text-[#0B0B0E] hover:bg-white disabled:opacity-60'
                                }`}
                            >
                                {saving
                                    ? <><Loader2 className="w-4 h-4 animate-spin" /> Saving…</>
                                    : saved
                                        ? <><Check className="w-4 h-4" /> Saved</>
                                        : 'Save preferences'}
                            </button>
                        </div>
                    </div>
                )}
            </div>
        </>
    );
}
