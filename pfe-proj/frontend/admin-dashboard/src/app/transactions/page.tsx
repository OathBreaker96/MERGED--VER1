"use client";

import React, { useState, useEffect, useCallback, useMemo } from "react";
import { useSearchParams } from "next/navigation";
import Table from "@/components/ui/Table";
import Input from "@/components/ui/Input";
import Badge from "@/components/ui/Badge";
import { TableSkeleton, PageHeaderSkeleton } from "@/components/ui/Skeleton";
import { useAuth } from "@/contexts/AuthContext";
import { useI18n } from "@/contexts/I18nContext";
import { fetchTransactions, type ApiAccountTransaction, fetchTransactionHistoryRequests, type ApiTransactionHistoryRequest, updateTransactionHistoryRequestStatus } from "@/lib/api";

function formatDate(createdAt: string): string {
  if (!createdAt) return "—";
  try {
    const d = new Date(createdAt);
    return d.toLocaleDateString(undefined, {
      year: "numeric",
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return createdAt;
  }
}

function formatAmount(amount: number, type: string): number {
  return type === "WITHDRAW" ? -Number(amount) : Number(amount);
}

export default function TransactionsPage() {
  const { token } = useAuth();
  const { t } = useI18n();
  const [transactions, setTransactions] = useState<ApiAccountTransaction[]>([]);
  const [historyRequests, setHistoryRequests] = useState<ApiTransactionHistoryRequest[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const searchParams = useSearchParams();
  const [search, setSearch] = useState(searchParams.get("q") || "");
  const [typeFilter, setTypeFilter] = useState<string>("all");
  const [activeTab, setActiveTab] = useState<"transactions" | "requests">("transactions");
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const { user } = useAuth();

  const loadTransactions = useCallback(async () => {
    if (!token) return;
    setLoading(true);
    setError(null);
    try {
      const [txData, reqData] = await Promise.all([
        fetchTransactions(token),
        fetchTransactionHistoryRequests(token).catch(() => []) // fail gracefully if endpoint not ready
      ]);
      setTransactions(txData);
      setHistoryRequests(reqData);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load data");
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    loadTransactions();
  }, [loadTransactions]);

  useEffect(() => {
    const q = searchParams.get("q");
    if (q !== null) {
      setSearch(q);
    } else {
      setSearch("");
    }
  }, [searchParams]);

  const filtered = useMemo(() => {
    let list = [...transactions];
    if (typeFilter !== "all") {
      const want = typeFilter === "income" ? "DEPOSIT" : "WITHDRAW";
      list = list.filter((t) => t.type === want);
    }
    if (search.trim()) {
      const s = search.toLowerCase();
      list = list.filter(
        (tx) =>
          tx.userName?.toLowerCase().includes(s) ||
          tx.type?.toLowerCase().includes(s)
      );
    }
    return list;
  }, [transactions, search, typeFilter]);

  const filteredRequests = useMemo(() => {
    let list = [...historyRequests];
    if (search.trim()) {
      const s = search.toLowerCase();
      list = list.filter((r) => r.userName?.toLowerCase().includes(s));
    }
    return list;
  }, [historyRequests, search]);

  const handleUpdateStatus = async (id: number, status: string) => {
    if (!token) return;
    try {
      await updateTransactionHistoryRequestStatus(token, id, status);
      await loadTransactions();
      if (user?.role === "CHARGE" && status === "APPROVED") {
        setSuccessMessage("Request approved! Please contact the backoffice team so they can send the client their transaction history via email.");
      }
    } catch (e: any) {
      alert(e.message || "Failed to update status");
    }
  };

  if (loading) {
    return (
      <div className="flex flex-col gap-6 w-full">
        <PageHeaderSkeleton />
        <TableSkeleton rows={6} columns={6} compact />
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex flex-col gap-6 w-full">
        <h2 className="text-xl font-semibold text-foreground">{t("transactions.title")}</h2>
        <p className="text-destructive">{error}</p>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-6 w-full">
      <h2 className="text-xl font-semibold text-foreground">{t("transactions.title")}</h2>
      <p className="text-sm text-muted">
        History of deposits and withdrawals from the Deposit page.
      </p>

      {successMessage && (
        <div className="bg-emerald-500/10 border border-emerald-500/20 text-emerald-500 px-4 py-3 rounded-xl flex justify-between items-center animate-in fade-in slide-in-from-top-2 duration-300">
          <p className="text-sm font-medium">{successMessage}</p>
          <button 
            onClick={() => setSuccessMessage(null)}
            className="text-emerald-500/60 hover:text-emerald-500 transition-colors"
          >
            ×
          </button>
        </div>
      )}
      <div className="flex flex-col sm:flex-row gap-4">
        <div className="flex-1 max-w-xs">
          <Input
            placeholder={t("common.search")}
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <select
          value={typeFilter}
          onChange={(e) => setTypeFilter(e.target.value)}
          className="bg-background border border-border-card rounded-xl px-4 py-2.5 text-foreground text-sm outline-none focus:border-accent-blue max-w-[180px]"
        >
          <option value="all">All types</option>
          <option value="income">Deposit</option>
          <option value="expense">Withdraw</option>
        </select>
      </div>
      
      <div className="flex gap-4 border-b border-border-card mb-2">
        <button
          className={`pb-2 px-1 text-sm font-medium border-b-2 transition-colors ${activeTab === 'transactions' ? 'border-accent-blue text-accent-blue' : 'border-transparent text-muted hover:text-foreground'}`}
          onClick={() => setActiveTab('transactions')}
        >
          Recent Transactions
        </button>
        <button
          className={`pb-2 px-1 text-sm font-medium border-b-2 transition-colors ${activeTab === 'requests' ? 'border-accent-blue text-accent-blue' : 'border-transparent text-muted hover:text-foreground'}`}
          onClick={() => setActiveTab('requests')}
        >
          History Requests
        </button>
      </div>

      {activeTab === 'transactions' ? (
        <Table<ApiAccountTransaction>
        keyExtractor={(row) => String(row.id)}
        columns={[
          { key: "userName", label: t("transactions.user"), render: (row) => row.userName || "—" },
          {
            key: "description",
            label: t("transactions.description"),
            render: (row) => (row.type === "DEPOSIT" ? "Deposit" : "Withdraw"),
          },
          {
            key: "type",
            label: t("transactions.type"),
            render: (row) => (
              <Badge variant={row.type === "DEPOSIT" ? "success" : "muted"}>
                {row.type === "DEPOSIT" ? "Deposit" : "Withdraw"}
              </Badge>
            ),
          },
          {
            key: "date",
            label: t("transactions.date"),
            render: (row) => formatDate(row.createdAt),
          },
          {
            key: "amount",
            label: t("transactions.amount"),
            render: (row) => {
              const amount = formatAmount(row.amount, row.type);
              return (
                <span className={amount < 0 ? "text-destructive" : "text-foreground"}>
                  {amount >= 0 ? "+" : ""}
                  {amount.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })} TND
                </span>
              );
            },
          },
          {
            key: "status",
            label: t("transactions.status"),
            render: () => <Badge variant="default">completed</Badge>,
          },
        ]}
        data={filtered}
        emptyMessage={t("common.noData")}
      />
      ) : (
        <Table<ApiTransactionHistoryRequest>
          keyExtractor={(row) => String(row.id)}
          columns={[
            { key: "userName", label: "User", render: (row) => row.userName || "—" },
            { key: "startDate", label: "Start Date", render: (row) => row.startDate },
            { key: "endDate", label: "End Date", render: (row) => row.endDate },
            { key: "createdAt", label: "Requested At", render: (row) => formatDate(row.createdAt) },
            {
              key: "status",
              label: "Status",
              render: (row) => (
                <Badge variant={(row.status === "APPROVED" || row.status === "PENDING_CHEF") ? "success" : row.status === "REJECTED" ? "danger" : "warning"}>
                  {(row.status === "PENDING_CHEF" || row.status === "APPROVED") ? "APPROVED" : row.status}
                </Badge>
              )
            },
            {
              key: "actions",
              label: "Actions",
              render: (row) => {
                if (row.status === "APPROVED" || row.status === "REJECTED" || row.status === "PENDING_CHEF") return <span className="text-muted text-xs">Closed</span>;
                const isCharge = user?.role === "CHARGE";
                const isChef = user?.role === "CHEF_AGENCE";
                
                if (isCharge && row.status === "PENDING_CHARGE") {
                  return (
                    <div className="flex gap-2">
                      <button className="text-xs bg-green-500/10 text-green-500 px-2 py-1 rounded hover:bg-green-500/20" onClick={() => handleUpdateStatus(row.id, "APPROVED")}>Approve</button>
                      <button className="text-xs bg-red-500/10 text-red-500 px-2 py-1 rounded hover:bg-red-500/20" onClick={() => handleUpdateStatus(row.id, "REJECTED")}>Reject</button>
                    </div>
                  );
                } else if (isChef && row.status === "PENDING_CHEF") {
                  return (
                    <div className="flex gap-2">
                      <button className="text-xs bg-green-500/10 text-green-500 px-2 py-1 rounded hover:bg-green-500/20" onClick={() => handleUpdateStatus(row.id, "APPROVED")}>Approve</button>
                      <button className="text-xs bg-red-500/10 text-red-500 px-2 py-1 rounded hover:bg-red-500/20" onClick={() => handleUpdateStatus(row.id, "REJECTED")}>Reject</button>
                    </div>
                  );
                }
                return <span className="text-muted text-xs">Waiting for {row.status === 'PENDING_CHARGE' ? 'Chargé' : 'Chef'}</span>;
              }
            }
          ]}
          data={filteredRequests}
          emptyMessage="No history requests found."
        />
      )}
    </div>
  );
}
