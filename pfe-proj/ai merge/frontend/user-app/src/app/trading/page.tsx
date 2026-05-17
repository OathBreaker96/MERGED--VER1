"use client";

import React, { useCallback, useState } from 'react';
import { Star } from 'lucide-react';
import { useLanguage } from '@/contexts/LanguageContext';
import TradingWidgets from '@/components/trading/TradingWidgets';
import WatchlistDrawer from '@/components/trading/WatchlistDrawer';
import TradingProfileModal from '@/components/trading/TradingProfileModal';

export default function TradingPage() {
    const { t } = useLanguage();

    const [drawerOpen,     setDrawerOpen]     = useState(false);
    const [watchlistCount, setWatchlistCount] = useState(0);
    const [profileOpen,    setProfileOpen]    = useState(false);
    const [chartSymbol,    setChartSymbol]    = useState('NASDAQ:AAPL');

    const handleSymbolSelect = useCallback((_symbol: string, tvSymbol: string) => {
        setChartSymbol(tvSymbol);
    }, []);

    return (
        <div className="flex flex-col w-full h-full pb-8">

            {/* Page header */}
            <div className="flex items-center justify-between mb-6">
                <h1 className="text-2xl font-semibold text-foreground">
                    {t('sidebar.trading')}
                </h1>

                {/* Watchlist trigger */}
                <button
                    onClick={() => setDrawerOpen(true)}
                    className="flex items-center gap-2 px-4 py-2 rounded-xl bg-[rgba(240,152,49,0.08)] border border-[rgba(240,152,49,0.2)] text-[#F09831] hover:bg-[rgba(240,152,49,0.15)] hover:border-[rgba(240,152,49,0.4)] transition-all text-sm font-medium"
                >
                    <Star className="w-4 h-4" fill={watchlistCount > 0 ? '#F09831' : 'none'} />
                    <span className="hidden sm:inline">Watchlist</span>
                    {watchlistCount > 0 && (
                        <span className="bg-[#F09831] text-[#0B0B0E] rounded-full text-[10px] font-bold px-1.5 py-0.5 leading-none">
                            {watchlistCount}
                        </span>
                    )}
                </button>
            </div>

            {/* Main content */}
            <TradingWidgets symbol={chartSymbol} />

            {/* Watchlist drawer — portalled to document.body to avoid transform containment */}
            <WatchlistDrawer
                isOpen={drawerOpen}
                count={watchlistCount}
                onClose={() => setDrawerOpen(false)}
                onOpen={() => setDrawerOpen(true)}
                onSymbolSelect={handleSymbolSelect}
                onProfileOpen={() => { setDrawerOpen(false); setProfileOpen(true); }}
                onCountChange={setWatchlistCount}
            />

            {/* Trading profile settings modal */}
            <TradingProfileModal
                isOpen={profileOpen}
                onClose={() => setProfileOpen(false)}
            />
        </div>
    );
}
