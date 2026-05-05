"use client";

import React, { useEffect, useState } from 'react';
import TransactionsTable from '@/components/dashboard/TransactionsTable';
import { useAuth } from '@/contexts/AuthContext';
import {
  fetchMyCards,
  fetchMyTransactions,
  submitTransactionHistoryRequest,
  fetchMyTransactionHistoryRequests,
  fetchTransactionHistoryResult,
  type ApiCard,
  type ApiAccountTransaction,
  type ApiTransactionHistoryRequest,
} from '@/lib/api';
import { Clock, CheckCircle2, XCircle, History, CalendarRange, ArrowDownToLine } from 'lucide-react';

function StatusBadge({ status }: { status: string }) {
  switch (status) {
    case 'PENDING_CHEF':
    case 'APPROVED':
      return (
        <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
          <CheckCircle2 className="w-3 h-3" /> Approved, check your email
        </span>
      );
    case 'REJECTED':
      return (
        <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-semibold bg-red-500/10 text-red-400 border border-red-500/20">
          <XCircle className="w-3 h-3" /> Rejected
        </span>
      );
    default:
      return (
        <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-semibold bg-blue-500/10 text-blue-400 border border-blue-500/20">
          <Clock className="w-3 h-3" /> Awaiting Chargé
        </span>
      );
  }
}

export default function TransactionsPage() {
  const { token } = useAuth();
  const [transactions, setTransactions] = useState<ApiAccountTransaction[]>([]);
  const [cards, setCards] = useState<ApiCard[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // ── Transaction history request state ──
  const [requests, setRequests] = useState<ApiTransactionHistoryRequest[]>([]);
  const [reqLoading, setReqLoading] = useState(false);
  const [showRequestForm, setShowRequestForm] = useState(false);
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [historyResults, setHistoryResults] = useState<Record<number, ApiAccountTransaction[]>>({});
  const [loadingHistory, setLoadingHistory] = useState<number | null>(null);

  // Max date for the range picker is 30 days ago (older than current 30-day window)
  const thirtyDaysAgo = new Date(Date.now() - 30 * 24 * 60 * 60 * 1000)
    .toISOString()
    .split('T')[0];

  useEffect(() => {
    if (!token) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    Promise.all([fetchMyTransactions(token), fetchMyCards(token)])
      .then(([txList, cardList]) => {
        setTransactions(txList);
        setCards(cardList);
      })
      .catch((err) =>
        setError(err instanceof Error ? err.message : 'Failed to load transactions')
      )
      .finally(() => setLoading(false));
  }, [token]);

  // Load existing requests
  useEffect(() => {
    if (!token) return;
    setReqLoading(true);
    fetchMyTransactionHistoryRequests(token)
      .then(setRequests)
      .catch(() => {})
      .finally(() => setReqLoading(false));
  }, [token]);

  const handleSubmitRequest = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token) return;
    if (!startDate || !endDate) {
      setSubmitError('Please select both a start and end date.');
      return;
    }
    if (new Date(endDate) >= new Date(thirtyDaysAgo)) {
      setSubmitError('End date must be earlier than the last 30 days.');
      return;
    }
    setSubmitError(null);
    setSubmitting(true);
    try {
      const req = await submitTransactionHistoryRequest(token, { startDate, endDate });
      setRequests((prev: ApiTransactionHistoryRequest[]) => [req, ...prev]);
      setShowRequestForm(false);
      setStartDate('');
      setEndDate('');
    } catch (e) {
      setSubmitError(e instanceof Error ? e.message : 'Failed to submit request');
    } finally {
      setSubmitting(false);
    }
  };

  const loadHistoryResult = async (requestId: number) => {
    if (!token) return;
    setLoadingHistory(requestId);
    try {
      const result = await fetchTransactionHistoryResult(token, requestId);
      setHistoryResults((prev: Record<number, ApiAccountTransaction[]>) => ({ ...prev, [requestId]: result }));
    } catch (e) {
      // silently fail – user will see empty state
    } finally {
      setLoadingHistory(null);
    }
  };

  if (loading) {
    return (
      <div className="flex flex-col gap-6 w-full h-full">
        <div className="bg-card border border-border-card rounded-2xl p-6 min-h-[400px] flex flex-col">
          <div className="flex justify-between mb-6">
            <div className="h-4 w-32 bg-muted/50 rounded animate-pulse" />
            <div className="flex gap-3">
              <div className="h-8 w-20 bg-muted/50 rounded animate-pulse" />
              <div className="h-8 w-24 bg-muted/50 rounded animate-pulse" />
            </div>
          </div>
          {[1, 2, 3, 4, 5].map((i) => (
            <div key={i} className="grid grid-cols-6 gap-4 py-3 border-b border-transparent">
              <div className="h-4 w-full bg-muted/40 rounded animate-pulse" />
              <div className="h-4 w-14 bg-muted/40 rounded animate-pulse" />
              <div className="h-4 w-12 bg-muted/40 rounded animate-pulse" />
              <div className="h-4 w-20 bg-muted/40 rounded animate-pulse" />
              <div className="h-4 w-16 bg-muted/40 rounded animate-pulse" />
              <div className="h-4 w-16 bg-muted/40 rounded animate-pulse ml-auto" />
            </div>
          ))}
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex flex-col gap-6 w-full h-full">
        <div className="bg-card border border-border-card rounded-2xl p-6 text-center text-muted">
          {error}
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-6 w-full h-full">
      {/* Current 30-day transactions table */}
      <TransactionsTable transactions={transactions} cards={cards} />

      {/* ── Older Transaction History Section ── */}
      <div className="bg-card border border-border-card rounded-2xl p-6">
        <div className="flex flex-col sm:flex-row justify-between sm:items-center gap-4 mb-5">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-[rgba(240,152,49,0.1)] flex items-center justify-center">
              <History className="w-4.5 h-4.5 text-[#F09831]" />
            </div>
            <div>
              <h3 className="text-base font-semibold text-foreground">Older Transaction History</h3>
              <p className="text-xs text-muted">Request access to transactions older than 30 days</p>
            </div>
          </div>
          <button
            onClick={() => setShowRequestForm((v: boolean) => !v)}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-[rgba(240,152,49,0.1)] text-[#F09831] border border-[rgba(240,152,49,0.2)] text-sm font-medium hover:bg-[rgba(240,152,49,0.18)] transition-colors"
          >
            <CalendarRange className="w-4 h-4" />
            {showRequestForm ? 'Cancel' : 'Request Access'}
          </button>
        </div>

        {/* Request form */}
        {showRequestForm && (
          <form
            onSubmit={handleSubmitRequest}
            className="mb-5 p-4 bg-background border border-border-card rounded-xl flex flex-col sm:flex-row gap-3 items-end"
          >
            <div className="flex-1 flex flex-col gap-1.5">
              <label className="text-xs text-muted font-medium">Start Date</label>
              <input
                type="date"
                value={startDate}
                max={thirtyDaysAgo}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setStartDate(e.target.value)}
                className="bg-card border border-border-card rounded-lg px-3 py-2 text-sm text-foreground focus:outline-none focus:border-[#F09831] transition-colors"
                required
              />
            </div>
            <div className="flex-1 flex flex-col gap-1.5">
              <label className="text-xs text-muted font-medium">End Date</label>
              <input
                type="date"
                value={endDate}
                max={thirtyDaysAgo}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setEndDate(e.target.value)}
                className="bg-card border border-border-card rounded-lg px-3 py-2 text-sm text-foreground focus:outline-none focus:border-[#F09831] transition-colors"
                required
              />
            </div>
            <div className="flex flex-col gap-1.5">
              {submitError && <p className="text-xs text-red-400">{submitError}</p>}
              <button
                type="submit"
                disabled={submitting}
                className="px-5 py-2 rounded-xl bg-[#F09831] text-white text-sm font-semibold hover:bg-[#d9872b] transition-colors disabled:opacity-50"
              >
                {submitting ? 'Submitting…' : 'Submit Request'}
              </button>
            </div>
          </form>
        )}

        {/* Existing requests list */}
        {reqLoading ? (
          <div className="space-y-3">
            {[1, 2].map((i) => (
              <div key={i} className="h-14 bg-muted/20 rounded-xl animate-pulse" />
            ))}
          </div>
        ) : requests.length === 0 ? (
          <p className="text-sm text-muted text-center py-6">No history requests yet.</p>
        ) : (
          <div className="space-y-3">
            {requests.map((req: ApiTransactionHistoryRequest) => (
              <div key={req.id} className="rounded-xl border border-border-card bg-background">
                <div className="flex flex-col sm:flex-row justify-between sm:items-center gap-3 p-4">
                  <div className="flex flex-col gap-1">
                    <span className="text-sm font-medium text-foreground">
                      {req.startDate} → {req.endDate}
                    </span>
                    <span className="text-xs text-muted">
                      Requested on {new Date(req.createdAt).toLocaleDateString()}
                    </span>
                  </div>
                  <div className="flex items-center gap-3">
                    <StatusBadge status={req.status} />
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
