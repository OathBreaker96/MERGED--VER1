"use client";

import React, { useState, useRef, useEffect, useCallback } from 'react';
import { Send, User, Loader2, Trash2 } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import { useAuth } from '@/contexts/AuthContext';
import { useNotifications } from '@/contexts/NotificationContext';
import { useTradingChat } from '@/contexts/TradingChatContext';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

// Re-export the type alias so the rest of the file is unchanged
type Message = import('@/contexts/TradingChatContext').ChatMessage;

export default function TradingChatbot() {
    const { token, logout } = useAuth();
    const { pendingChatQuery, clearPendingChatQuery } = useNotifications();

    // Persistent state — survives navigation (lives in TradingChatContext)
    const { messages, setMessages, conversationId, setConversationId, clearConversation } =
        useTradingChat();

    const [inputValue, setInputValue] = useState('');
    const [isTyping, setIsTyping]     = useState(false);
    const messagesEndRef = useRef<HTMLDivElement>(null);
    const inputRef       = useRef<HTMLInputElement>(null);

    // -----------------------------------------------------------------------
    // Auto-scroll
    // -----------------------------------------------------------------------
    const scrollToBottom = useCallback(() => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, []);

    useEffect(() => {
        scrollToBottom();
    }, [messages, isTyping, scrollToBottom]);

    // -----------------------------------------------------------------------
    // Core send — accepts text directly so it can be called from both the
    // form submit and the pendingChatQuery effect.
    // -----------------------------------------------------------------------
    const sendMessage = useCallback(async (text: string) => {
        if (!text.trim() || isTyping || !token) return;

        const userMsg: Message = {
            id: `msg-${Date.now()}`,
            text,
            sender: 'user',
            timestamp: new Date(),
        };
        setMessages((prev: Message[]) => [...prev, userMsg]);
        setIsTyping(true);

        try {
            const res = await fetch(`${API_BASE}/trading/chat`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${token}`,
                },
                body: JSON.stringify({
                    message: text,
                    conversation_id: conversationId,
                }),
            });

            if (!res.ok) {
                const err = await res.json().catch(() => ({})) as { detail?: string };
                if (res.status === 401 || res.status === 403) {
                    logout();
                    return;
                }
                if (res.status === 404 && conversationId !== null) {
                    setConversationId(null);
                    setIsTyping(false);
                    sendMessage(text);
                    return;
                }
                throw new Error(err.detail || `HTTP ${res.status}`);
            }

            const data = await res.json() as { reply: string; conversation_id: number };
            setConversationId(data.conversation_id);

            setMessages((prev: Message[]) => [...prev, {
                id: `msg-${Date.now() + 1}`,
                text: data.reply,
                sender: 'ai',
                timestamp: new Date(),
            }]);
        } catch (err: unknown) {
            const errorText = err instanceof Error ? err.message : 'Unknown error';
            setMessages((prev: Message[]) => [...prev, {
                id: `err-${Date.now()}`,
                text: `⚠️ Error: ${errorText}. Please try again.`,
                sender: 'ai',
                timestamp: new Date(),
            }]);
        } finally {
            setIsTyping(false);
            inputRef.current?.focus();
        }
    }, [isTyping, token, conversationId, logout]);

    // -----------------------------------------------------------------------
    // Form submit
    // -----------------------------------------------------------------------
    const handleSendMessage = useCallback((e?: React.FormEvent) => {
        e?.preventDefault();
        const text = inputValue.trim();
        if (!text) return;
        setInputValue('');
        sendMessage(text);
    }, [inputValue, sendMessage]);

    // -----------------------------------------------------------------------
    // Consume pendingChatQuery (set by NotificationContext when user clicks
    // a toast or notification-center item)
    // -----------------------------------------------------------------------
    useEffect(() => {
        if (!pendingChatQuery) return;
        clearPendingChatQuery();
        sendMessage(pendingChatQuery);
    }, [pendingChatQuery, clearPendingChatQuery, sendMessage]);

    // -----------------------------------------------------------------------
    // Clear conversation
    // -----------------------------------------------------------------------
    const handleClearChat = useCallback(async () => {
        if (conversationId && token) {
            try {
                await fetch(`${API_BASE}/trading/conversations/${conversationId}`, {
                    method: 'DELETE',
                    headers: { 'Authorization': `Bearer ${token}` },
                });
            } catch { /* ignore */ }
        }
        clearConversation();
    }, [conversationId, token, clearConversation]);

    // -----------------------------------------------------------------------
    // Quick suggestion chips
    // -----------------------------------------------------------------------
    const suggestions = [
        '📊 BTC analysis',
        '📈 AAPL signals',
        '💱 EUR/USD outlook',
        '🛢 Oil market',
        '⚡ Market overview',
    ];

    const handleSuggestion = (s: string) => {
        setInputValue(s.replace(/^[^\s]+\s/, ''));
        inputRef.current?.focus();
    };

    // -----------------------------------------------------------------------
    // Render
    // -----------------------------------------------------------------------
    return (
        <div className="flex flex-col h-full bg-card rounded-2xl border border-border-card overflow-hidden min-w-[300px]">

            {/* Header */}
            <div className="flex items-center justify-between p-4 border-b border-border-card bg-[rgba(240,152,49,0.05)] shrink-0">
                <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-full flex items-center justify-center shrink-0 overflow-hidden">
                        {/* eslint-disable-next-line @next/next/no-img-element */}
                        <img src="/bot-logo.png" alt="MarketMind" className="w-full h-full object-cover" />
                    </div>
                    <div>
                        <h3 className="text-foreground font-medium text-[15px]">MarketMind AI</h3>
                        <p className="text-xs text-[#F09831]">Live · All Markets</p>
                    </div>
                </div>
                <button
                    onClick={handleClearChat}
                    className="w-7 h-7 rounded-lg flex items-center justify-center text-muted hover:text-foreground hover:bg-[#212128] transition-colors"
                    title="Clear conversation"
                >
                    <Trash2 className="w-3.5 h-3.5" />
                </button>
            </div>

            {/* Messages */}
            <div className="flex-1 overflow-y-auto p-4 flex flex-col gap-4 scrollbar-hide">
                {messages.map((msg) => (
                    <div
                        key={msg.id}
                        className={`flex gap-3 max-w-[90%] ${msg.sender === 'user' ? 'ml-auto flex-row-reverse' : ''}`}
                    >
                        <div className={`w-8 h-8 rounded-full flex items-center justify-center shrink-0 overflow-hidden ${msg.sender === 'user' ? 'bg-[#212128] text-foreground' : ''}`}>
                            {msg.sender === 'user'
                                ? <User className="w-4 h-4" />
                                : /* eslint-disable-next-line @next/next/no-img-element */
                                  <img src="/bot-logo.png" alt="AI" className="w-full h-full object-cover" />
                            }
                        </div>

                        <div className={`flex flex-col gap-1 ${msg.sender === 'user' ? 'items-end' : 'items-start'}`}>
                            <div className={`p-3 rounded-2xl text-[13px] leading-relaxed ${
                                msg.sender === 'user'
                                    ? 'bg-[#F09831] text-[#0B0B0E] rounded-tr-sm font-medium'
                                    : 'bg-[#212128] text-[#E0E0E0] rounded-tl-sm'
                            }`}>
                                {msg.sender === 'ai' ? (
                                    <div className="prose prose-invert prose-sm max-w-none [&>p]:mb-2 [&>ul]:mb-2 [&>ol]:mb-2 [&_strong]:text-[#F09831]">
                                        <ReactMarkdown>{msg.text}</ReactMarkdown>
                                    </div>
                                ) : (
                                    msg.text
                                )}
                            </div>
                            <span className="text-[10px] text-muted px-1">
                                {msg.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                            </span>
                        </div>
                    </div>
                ))}

                {/* Typing indicator */}
                {isTyping && (
                    <div className="flex gap-3 max-w-[85%]">
                        <div className="w-8 h-8 rounded-full shrink-0 overflow-hidden">
                            {/* eslint-disable-next-line @next/next/no-img-element */}
                            <img src="/bot-logo.png" alt="AI" className="w-full h-full object-cover" />
                        </div>
                        <div className="p-3 rounded-2xl rounded-tl-sm bg-[#212128] flex items-center gap-2">
                            <Loader2 className="w-4 h-4 text-[#F09831] animate-spin" />
                            <span className="text-xs text-muted">Analyzing markets…</span>
                        </div>
                    </div>
                )}
                <div ref={messagesEndRef} />
            </div>

            {/* Suggestion chips */}
            {messages.length <= 2 && (
                <div className="px-4 pb-2 flex gap-2 flex-wrap shrink-0">
                    {suggestions.map(s => (
                        <button
                            key={s}
                            onClick={() => handleSuggestion(s)}
                            className="text-[11px] px-2.5 py-1 rounded-full bg-[#212128] text-muted hover:text-foreground hover:bg-[#2a2a32] transition-colors border border-border-card"
                        >
                            {s}
                        </button>
                    ))}
                </div>
            )}

            {/* Input */}
            <form
                onSubmit={handleSendMessage}
                className="p-4 border-t border-border-card bg-background flex gap-3 shrink-0"
            >
                <input
                    ref={inputRef}
                    type="text"
                    value={inputValue}
                    onChange={(e) => setInputValue(e.target.value)}
                    placeholder="Ask about AAPL, BTC, EUR/USD…"
                    disabled={isTyping || !token}
                    className="flex-1 bg-card border border-border-card rounded-xl px-4 py-3 text-sm text-foreground placeholder:text-muted outline-none focus:border-[#F09831] transition-colors disabled:opacity-50"
                />
                <button
                    type="submit"
                    disabled={!inputValue.trim() || isTyping || !token}
                    className="w-[46px] h-[46px] rounded-xl bg-[#F09831] text-[#0B0B0E] flex items-center justify-center shrink-0 transition-all hover:bg-white disabled:opacity-50 disabled:hover:bg-[#F09831] disabled:cursor-not-allowed"
                >
                    <Send className="w-5 h-5 ml-0.5" />
                </button>
            </form>
        </div>
    );
}
