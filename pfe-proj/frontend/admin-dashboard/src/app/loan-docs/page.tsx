"use client";

import React, { useState, useEffect, useCallback } from "react";
import { useAuth } from "@/contexts/AuthContext";
import { useI18n } from "@/contexts/I18nContext";
import {
  fetchLoanRequiredDocs,
  addLoanRequiredDoc,
  deleteLoanRequiredDoc,
  ApiLoanRequiredDoc,
} from "@/lib/api";
import {
  FilePlus2,
  Trash2,
  ChevronRight,
  FileText,
  Plus,
  Loader2,
  AlertCircle,
  ShieldAlert,
} from "lucide-react";

// All valid loan types matching the backend
const LOAN_TYPES = [
  { id: "CREDEX",           label: "Credex — Consumer Credit" },
  { id: "TAKSIT",           label: "Taksit — Instalment Credit" },
  { id: "ETUDES",           label: "Etudes — Study Credit" },
  { id: "RACHAT",           label: "Rachat — Debt Consolidation" },
  { id: "AUTO_NEUF",        label: "Auto Neuf — New Vehicle" },
  { id: "AUTO_OCCASION",    label: "Auto Occasion — Used Vehicle" },
  { id: "MELKI",            label: "Melki — Real Estate Acquisition" },
  { id: "BINAA",            label: "Binaa — Construction" },
  { id: "ARDHI",            label: "Ardhi — Land Purchase" },
  { id: "PREMIER_LOGEMENT", label: "Premier Logement — First Home" },
  { id: "DARI_FI_BLEDI",    label: "Dari Fi Bledi — Diaspora Housing" },
];

export default function LoanDocsPage() {
  const { token, user } = useAuth();
  const { t } = useI18n();

  const [selectedType, setSelectedType] = useState<string | null>(null);
  const [docs, setDocs] = useState<ApiLoanRequiredDoc[]>([]);
  const [loadingDocs, setLoadingDocs] = useState(false);
  const [docError, setDocError] = useState<string | null>(null);

  const [newDocName, setNewDocName] = useState("");
  const [adding, setAdding] = useState(false);
  const [addError, setAddError] = useState<string | null>(null);

  // Guard: only SUPER_ADMIN
  if (user?.role !== "SUPER_ADMIN") {
    return (
      <div className="flex flex-col items-center justify-center gap-4 min-h-[40vh]">
        <ShieldAlert className="w-12 h-12 text-red-400" />
        <p className="text-lg font-semibold text-foreground">Access Denied</p>
        <p className="text-muted text-sm">This section is restricted to Super Admin users only.</p>
      </div>
    );
  }

  const loadDocs = useCallback(async (loanType: string) => {
    if (!token) return;
    setLoadingDocs(true);
    setDocError(null);
    try {
      const data = await fetchLoanRequiredDocs(token, loanType);
      setDocs(data);
    } catch (e: unknown) {
      setDocError(e instanceof Error ? e.message : t("loanDocs.errorLoad"));
    } finally {
      setLoadingDocs(false);
    }
  }, [token, t]);

  useEffect(() => {
    if (selectedType) {
      setDocs([]);
      setNewDocName("");
      setAddError(null);
      loadDocs(selectedType);
    }
  }, [selectedType, loadDocs]);

  const handleAdd = async () => {
    if (!token || !selectedType || !newDocName.trim()) return;
    setAdding(true);
    setAddError(null);
    try {
      const created = await addLoanRequiredDoc(token, selectedType, newDocName.trim());
      setDocs((prev) => [...prev, created]);
      setNewDocName("");
    } catch (e: unknown) {
      setAddError(e instanceof Error ? e.message : t("loanDocs.errorAdd"));
    } finally {
      setAdding(false);
    }
  };

  const handleDelete = async (doc: ApiLoanRequiredDoc) => {
    if (!token || !selectedType) return;
    if (doc.isSystem) {
      alert("System documents cannot be deleted.");
      return;
    }
    if (!window.confirm(t("loanDocs.confirmDelete"))) return;
    try {
      await deleteLoanRequiredDoc(token, selectedType, doc.id);
      setDocs((prev) => prev.filter((d) => d.id !== doc.id));
    } catch (e: unknown) {
      alert(e instanceof Error ? e.message : t("loanDocs.errorDelete"));
    }
  };

  const selectedLoan = LOAN_TYPES.find((l) => l.id === selectedType);

  return (
    <div className="flex flex-col gap-6 max-w-6xl mx-auto">
      {/* Header */}
      <div className="flex flex-col gap-1">
        <h1 className="text-2xl font-bold text-foreground flex items-center gap-3">
          <FilePlus2 className="w-6 h-6 text-accent-blue" />
          {t("loanDocs.title")}
        </h1>
        <p className="text-sm text-muted">{t("loanDocs.subtitle")}</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-[280px_1fr] gap-6 items-start">

        {/* Loan Type List Panel */}
        <div className="bg-card border border-border-card rounded-2xl overflow-hidden shadow-sm">
          <div className="px-4 py-3 border-b border-border-card bg-[#121212]">
            <p className="text-xs font-semibold text-muted uppercase tracking-wider">
              {t("loanDocs.selectLoan")}
            </p>
          </div>
          <ul className="divide-y divide-border-card">
            {LOAN_TYPES.map((lt) => {
              const isActive = selectedType === lt.id;
              return (
                <li key={lt.id}>
                  <button
                    id={`loan-type-${lt.id}`}
                    onClick={() => setSelectedType(lt.id)}
                    className={`w-full flex items-center justify-between px-4 py-3 text-sm font-medium text-left transition-colors group ${
                      isActive
                        ? "bg-accent-bg text-accent-blue"
                        : "text-muted hover:bg-card hover:text-foreground"
                    }`}
                  >
                    <span className="truncate">{lt.label}</span>
                    <ChevronRight
                      className={`w-4 h-4 shrink-0 transition-transform ${
                        isActive ? "text-accent-blue rotate-90" : "group-hover:translate-x-0.5"
                      }`}
                    />
                  </button>
                </li>
              );
            })}
          </ul>
        </div>

        {/* Document Management Panel */}
        <div className="bg-card border border-border-card rounded-2xl shadow-sm overflow-hidden">
          {!selectedType ? (
            <div className="flex flex-col items-center justify-center py-20 px-8 gap-4 text-center">
              <div className="w-14 h-14 rounded-full bg-accent-bg flex items-center justify-center">
                <FileText className="w-7 h-7 text-accent-blue" />
              </div>
              <p className="text-foreground font-semibold text-base">{t("loanDocs.selectLoan")}</p>
              <p className="text-muted text-sm max-w-xs">{t("loanDocs.selectLoanHint")}</p>
            </div>
          ) : (
            <>
              {/* Panel header */}
              <div className="px-6 py-4 border-b border-border-card bg-[#121212] flex items-center gap-3">
                <FilePlus2 className="w-5 h-5 text-accent-blue" />
                <div>
                  <p className="text-sm font-semibold text-foreground">{selectedLoan?.label}</p>
                  <p className="text-xs text-muted">{t("loanDocs.requiredDocuments")}</p>
                </div>
              </div>

              {/* Add new custom document form */}
              <div className="px-6 py-4 border-b border-border-card">
                <div className="flex gap-3">
                  <input
                    id="new-doc-name-input"
                    type="text"
                    value={newDocName}
                    onChange={(e) => setNewDocName(e.target.value)}
                    onKeyDown={(e) => e.key === "Enter" && handleAdd()}
                    placeholder={t("loanDocs.documentNamePlaceholder")}
                    maxLength={100}
                    className="flex-1 bg-[#0d0d0d] border border-border-card text-sm rounded-xl px-4 py-2.5 text-foreground placeholder:text-muted focus:outline-none focus:border-accent-blue transition-colors"
                  />
                  <button
                    id="add-doc-btn"
                    onClick={handleAdd}
                    disabled={adding || !newDocName.trim()}
                    className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-accent-blue hover:bg-accent-blue/90 text-white text-sm font-semibold transition-colors disabled:opacity-50 disabled:cursor-not-allowed shrink-0"
                  >
                    {adding ? (
                      <Loader2 className="w-4 h-4 animate-spin" />
                    ) : (
                      <Plus className="w-4 h-4" />
                    )}
                    {adding ? t("loanDocs.adding") : t("loanDocs.addDocument")}
                  </button>
                </div>
                {addError && (
                  <p className="mt-2 text-xs text-red-400 flex items-center gap-1.5">
                    <AlertCircle className="w-3.5 h-3.5" />
                    {addError}
                  </p>
                )}
              </div>

              {/* Document list — entirely DB-driven; isSystem flag controls read-only vs deletable */}
              <div className="min-h-[180px]">
                {loadingDocs ? (
                  <div className="flex items-center justify-center py-12 gap-2 text-muted text-sm">
                    <Loader2 className="w-4 h-4 animate-spin" />
                    Loading...
                  </div>
                ) : docError ? (
                  <div className="flex items-center justify-center py-12 gap-2 text-red-400 text-sm">
                    <AlertCircle className="w-4 h-4" />
                    {docError}
                  </div>
                ) : docs.length === 0 ? (
                  <div className="flex flex-col items-center justify-center py-12 gap-2 text-muted text-sm">
                    <FileText className="w-8 h-8 opacity-30" />
                    <p>{t("loanDocs.noDocuments")}</p>
                  </div>
                ) : (
                  <ul className="divide-y divide-border-card">
                    {docs.map((doc, idx) => (
                      <li
                        key={doc.id}
                        className={`flex items-center justify-between px-6 py-3.5 transition-colors group ${
                          doc.isSystem ? "bg-[#121212]/30" : "hover:bg-[#121212]/50"
                        }`}
                      >
                        <div className="flex items-center gap-3">
                          <span className="text-xs font-mono text-muted w-6 text-right shrink-0">
                            {idx + 1}.
                          </span>
                          <FileText
                            className={`w-4 h-4 shrink-0 ${doc.isSystem ? "text-muted" : "text-accent-blue"}`}
                          />
                          <span className={`text-sm font-medium ${doc.isSystem ? "text-muted" : "text-foreground"}`}>
                            {doc.docName}
                          </span>
                        </div>
                        {doc.isSystem ? (
                          <span className="px-2 py-0.5 rounded-md bg-border-card text-[10px] font-bold text-muted uppercase tracking-tighter">
                            System
                          </span>
                        ) : (
                          <button
                            id={`delete-doc-${doc.id}`}
                            onClick={() => handleDelete(doc)}
                            className="opacity-0 group-hover:opacity-100 flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold text-red-400 hover:text-red-300 hover:bg-red-500/10 rounded-lg transition-all"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                            {t("common.delete")}
                          </button>
                        )}
                      </li>
                    ))}
                  </ul>
                )}
              </div>

              {/* Footer count */}
              {!loadingDocs && docs.length > 0 && (
                <div className="px-6 py-3 border-t border-border-card bg-[#121212]">
                  <p className="text-xs text-muted">
                    {docs.filter((d) => !d.isSystem).length} custom +{" "}
                    {docs.filter((d) => d.isSystem).length} system ={" "}
                    {docs.length} total documents
                  </p>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
