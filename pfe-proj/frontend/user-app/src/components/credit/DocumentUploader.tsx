"use client";

import React, { useState, useEffect } from "react";
import { UploadCloud, Trash2, FileText, CheckCircle2, Loader2 } from "lucide-react";
import { useLanguage } from "@/contexts/LanguageContext";
import {
  ApiLoanDocument,
  ApiLoanRequiredDoc,
  uploadLoanDocument,
  fetchLoanDocuments,
  deleteLoanDocument,
  submitLoanApplication,
  fetchLoanRequiredDocs,
} from "@/lib/api";
import { useAuth } from "@/contexts/AuthContext";
import { en } from "@/translations/en";
import { fr } from "@/translations/fr";

type Props = {
  loanId: number;
  loanType: string;
  employmentType: string;
  onNext: () => void;
  onBack: () => void;
};

export function DocumentUploader({ loanId, loanType, onNext, onBack }: Props) {
  const { language } = useLanguage();
  const { token } = useAuth();
  const t = language === "en" ? en.credit : fr.credit;

  const [documents, setDocuments] = useState<ApiLoanDocument[]>([]);
  const [requiredDocs, setRequiredDocs] = useState<ApiLoanRequiredDoc[]>([]);
  const [loadingReqs, setLoadingReqs] = useState(true);
  const [uploading, setUploading] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  // Fetch already-uploaded documents for this loan application
  useEffect(() => {
    if (token && loanId) {
      fetchLoanDocuments(token, loanId).then(setDocuments).catch(console.error);
    }
  }, [token, loanId]);

  // Fetch required document list from DB — single source of truth, no hardcoding
  useEffect(() => {
    if (token && loanType) {
      setLoadingReqs(true);
      fetchLoanRequiredDocs(token, loanType)
        .then(setRequiredDocs)
        .catch(console.error)
        .finally(() => setLoadingReqs(false));
    }
  }, [token, loanType]);

  const handleUpload = async (docType: string, e: React.ChangeEvent<HTMLInputElement>) => {
    if (!e.target.files || !e.target.files[0] || !token) return;
    const file = e.target.files[0];
    setUploading(docType);
    try {
      const doc = await uploadLoanDocument(token, loanId, docType, file);
      // Replace any existing upload for this type (re-upload)
      setDocuments((prev) => [...prev.filter((d) => d.docType !== docType), doc]);
    } catch {
      alert("Failed to upload document");
    } finally {
      setUploading(null);
      e.target.value = ""; // allow same file to be re-selected after deletion
    }
  };

  const handleDelete = async (docId: number) => {
    if (!token) return;
    try {
      await deleteLoanDocument(token, loanId, docId);
      setDocuments((prev) => prev.filter((d) => d.id !== docId));
    } catch {
      alert("Failed to delete document");
    }
  };

  const handleSubmit = async () => {
    if (!token) return;
    setSubmitting(true);
    try {
      await submitLoanApplication(token, loanId);
      onNext();
    } catch {
      alert("Failed to submit application");
    } finally {
      setSubmitting(false);
    }
  };

  const allRequiredUploaded =
    requiredDocs.length > 0 &&
    requiredDocs.every((req) => documents.some((d) => d.docType === req.docName));

  return (
    <div className="bg-card border border-border-card rounded-[24px] p-8">
      <h2 className="text-2xl font-semibold text-foreground mb-2">{t.documents.title}</h2>
      <p className="text-muted mb-8 text-sm">Please upload all required files to process your request.</p>

      {loadingReqs ? (
        <div className="flex items-center justify-center py-16 gap-3 text-muted">
          <Loader2 className="w-5 h-5 animate-spin" />
          <span className="text-sm">Loading required documents…</span>
        </div>
      ) : requiredDocs.length === 0 ? (
        <p className="text-muted text-sm py-8 text-center">
          No document requirements configured for this loan type.
        </p>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {requiredDocs.map((req) => {
            const uploadedDoc = documents.find((d) => d.docType === req.docName);
            const isUploading = uploading === req.docName;

            return (
              <div
                key={req.id}
                className={`border rounded-xl p-4 flex flex-col gap-3 transition-colors ${
                  uploadedDoc
                    ? "bg-emerald-500/5 border-emerald-500/30"
                    : "bg-[#121212] border-[#333333]"
                }`}
              >
                <div className="flex justify-between items-center">
                  <div className="flex items-center gap-2">
                    <FileText
                      className={`w-5 h-5 ${uploadedDoc ? "text-emerald-500" : "text-muted"}`}
                    />
                    <span className="font-medium text-white text-sm">{req.docName}</span>
                  </div>
                  {uploadedDoc && <CheckCircle2 className="w-5 h-5 text-emerald-500" />}
                </div>

                {uploadedDoc ? (
                  <div className="flex items-center justify-between mt-2 pt-3 border-t border-[#333333]/50">
                    <span className="text-xs text-muted truncate max-w-[200px]">
                      {uploadedDoc.fileName}
                    </span>
                    <button
                      onClick={() => handleDelete(uploadedDoc.id)}
                      className="text-xs text-red-400 hover:text-red-300 flex items-center gap-1"
                    >
                      <Trash2 className="w-3 h-3" />
                      {t.documents.delete}
                    </button>
                  </div>
                ) : (
                  <div className="mt-2 text-center w-full relative">
                    <label
                      className={`w-full py-2 px-4 rounded-lg bg-[#222222] hover:bg-[#2a2a2a] border border-dashed border-[#444] text-xs text-muted font-medium cursor-pointer flex items-center justify-center gap-2 transition-colors ${
                        isUploading ? "opacity-50 pointer-events-none" : ""
                      }`}
                    >
                      <UploadCloud className="w-4 h-4" />
                      {isUploading ? "Uploading…" : t.documents.upload}
                      <input
                        type="file"
                        className="hidden"
                        onChange={(e) => handleUpload(req.docName, e)}
                        accept="image/*,.pdf"
                      />
                    </label>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      <div className="flex justify-between items-center pt-8 mt-6 border-t border-[#333333]">
        <button
          type="button"
          onClick={onBack}
          className="px-6 py-3 rounded-full border border-[#333333] hover:bg-[#333333] text-white font-medium transition-colors"
        >
          {t.back}
        </button>
        <button
          onClick={handleSubmit}
          disabled={!allRequiredUploaded || submitting}
          className={`px-6 py-3 rounded-full font-medium transition-all shadow-lg shadow-primary/25 flex items-center gap-2 ${
            allRequiredUploaded && !submitting
              ? "bg-primary hover:bg-primary/90 text-white"
              : "bg-[#333333] text-muted cursor-not-allowed"
          }`}
        >
          {submitting ? "Submitting…" : t.submit}
        </button>
      </div>
    </div>
  );
}
