"use client";

import React, {
    createContext,
    useCallback,
    useContext,
    useState,
} from 'react';

export interface ChatMessage {
    id: string;
    text: string;
    sender: 'user' | 'ai';
    timestamp: Date;
}

export const WELCOME_MESSAGE: ChatMessage = {
    id: 'msg-init',
    text: "Hello! I'm **MarketMind**, your Attijari AI trading analyst.\n\nI have access to:\n- 📊 Live prices & technical indicators (RSI, MACD, Bollinger Bands)\n- 📰 Real-time news from global financial sources\n- 🌍 Geopolitical events (wars, sanctions, leadership changes)\n- 📱 Social sentiment (Reddit, StockTwits)\n\nAsk me anything about **crypto, stocks, forex, commodities, indices, ETFs, bonds, options, futures, CFDs or NFTs**.\n\nType `more details` or `signals` after any response to get specific entry/exit levels.",
    sender: 'ai',
    timestamp: new Date(),
};

interface TradingChatContextValue {
    messages: ChatMessage[];
    conversationId: number | null;
    setMessages: React.Dispatch<React.SetStateAction<ChatMessage[]>>;
    setConversationId: React.Dispatch<React.SetStateAction<number | null>>;
    clearConversation: () => void;
}

const TradingChatContext = createContext<TradingChatContextValue | null>(null);

export function TradingChatProvider({ children }: { children: React.ReactNode }) {
    const [messages, setMessages]             = useState<ChatMessage[]>([WELCOME_MESSAGE]);
    const [conversationId, setConversationId] = useState<number | null>(null);

    const clearConversation = useCallback(() => {
        setMessages([WELCOME_MESSAGE]);
        setConversationId(null);
    }, []);

    return (
        <TradingChatContext.Provider value={{
            messages,
            conversationId,
            setMessages,
            setConversationId,
            clearConversation,
        }}>
            {children}
        </TradingChatContext.Provider>
    );
}

export function useTradingChat() {
    const ctx = useContext(TradingChatContext);
    if (!ctx) throw new Error('useTradingChat must be used within TradingChatProvider');
    return ctx;
}
