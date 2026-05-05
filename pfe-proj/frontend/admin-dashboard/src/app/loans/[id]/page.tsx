"use client";

import React, { useState, useEffect } from "react";
import { useParams, useRouter } from "next/navigation";
import { useAuth } from "@/contexts/AuthContext";
import { useI18n } from "@/contexts/I18nContext";
import { ArrowLeft, Save, Download, FileText, File, CheckCircle2, XCircle, Clock, ShieldCheck, CalendarPlus, Trash2 } from "lucide-react";
import {
  fetchAdminLoanApplication,
  fetchAdminLoanDocuments,
  fetchLoanRequiredDocs,
  updateAdminLoanStatus,
  downloadAdminLoanDocument,
  deleteAdminLoanDocument,
  chargeApproveLoan,
  chefApproveLoan,
  createAdminAppointment,
  ApiAdminLoanApplication,
  ApiAdminLoanDocument,
  ApiLoanRequiredDoc,
} from "@/lib/api";

export default function LoanDetailAdminPage() {
  const { id } = useParams();
  const router = useRouter();
  const { token, user } = useAuth();
  const { t } = useI18n();
  const role = user?.role;

  const [loan, setLoan] = useState<ApiAdminLoanApplication | null>(null);
  const [docs, setDocs] = useState<ApiAdminLoanDocument[]>([]);
  const [requiredDocs, setRequiredDocs] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);

  const [status, setStatus] = useState<string>("PENDING");
  const [notes, setNotes] = useState<string>("");
  const [saving, setSaving] = useState(false);

  const [showApptModal, setShowApptModal] = useState(false);
  const [apptData, setApptData] = useState({ date: "", time: "" });

  useEffect(() => {
    if (!token || !id) return;
    const loadInfo = async () => {
      try {
        setLoading(true);
        const lId = Number(id);
        const [loanData, docsData] = await Promise.all([
          fetchAdminLoanApplication(token, lId),
          fetchAdminLoanDocuments(token, lId)
        ]);
        setLoan(loanData);
        setDocs(docsData);
        if (loanData) {
          setStatus(loanData.status);
          setNotes(loanData.adminNotes || "");

          // Fetch requirements directly from DB — no hardcoded logic
          try {
            const reqs = await fetchLoanRequiredDocs(token, loanData.loanType);
            setRequiredDocs(reqs.map(r => r.docName));
          } catch (err) {
            console.error("Failed to load requirements", err);
          }
        }
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    };
    loadInfo();
  }, [id, token]);

  const handleSave = async () => {
    if (!token || !loan) return;
    try {
      setSaving(true);
      const updated = await updateAdminLoanStatus(token, loan.id, status as any, notes);
      setLoan(updated);
      alert("Status updated successfully");
    } catch (e) {
      alert("Failed to update status");
    } finally {
      setSaving(false);
    }
  };

  /** Chargé approves this loan (first step) — calls dedicated backend endpoint */
  const handleChargeApprove = async () => {
    if (!token || !loan) return;
    try {
      setSaving(true);
      const updated = await chargeApproveLoan(token, loan.id);
      setLoan(updated);
      setStatus(updated.status);
      alert("Loan approved by Chargé – status moved to Under Review");
    } catch (e: any) {
      alert(e.message || "Failed to approve");
    } finally {
      setSaving(false);
    }
  };

  /** Chef d'Agence gives final approval (second step) — backend enforces chargeApproved first */
  const handleChefApprove = async () => {
    if (!token || !loan) return;
    try {
      setSaving(true);
      const updated = await chefApproveLoan(token, loan.id);
      setLoan(updated);
      setStatus(updated.status);
      alert("Loan fully approved by Chef d'Agence");
    } catch (e: any) {
      alert(e.message || "Failed to approve");
    } finally {
      setSaving(false);
    }
  };

  const openApptModal = () => {
    setApptData({ date: "", time: "" });
    setShowApptModal(true);
  };

  const handleCreateAppt = async () => {
    if (!token || !loan) return;
    if (!apptData.date || !apptData.time) {
      alert("Please fill in both date and time");
      return;
    }
    try {
      setSaving(true);
      await createAdminAppointment(token, {
        userId: loan.userId,
        serviceId: 0, // Backend will auto-select
        branchId: 0,  // Backend will auto-select
        date: apptData.date,
        time: apptData.time
      });
      alert("Appointment created successfully for the client");
      setShowApptModal(false);
    } catch (e: any) {
      alert(e.message || "Failed to create appointment");
    } finally {
      setSaving(false);
    }
  };

  const handleDownload = async (doc: ApiAdminLoanDocument) => {
    if (!token) return;
    try {
      const blob = await downloadAdminLoanDocument(token, loan!.id, doc.id);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = doc.fileName;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      a.remove();
    } catch (e) {
      alert("Download failed");
    }
  };

  const handleDeleteDoc = async (doc: ApiAdminLoanDocument) => {
    if (!token || !loan) return;
    if (!window.confirm(t("loanDocs.confirmDelete") || "Delete this document?")) return;
    try {
      setSaving(true);
      await deleteAdminLoanDocument(token, loan.id, doc.id);
      setDocs(prev => prev.filter(d => d.id !== doc.id));
    } catch (e: any) {
      alert(e.message || "Failed to delete document");
    } finally {
      setSaving(false);
    }
  };

  const getStatusBadge = (s: string) => {
    switch (s) {
      case "APPROVED":
        return <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20"><CheckCircle2 className="w-3.5 h-3.5" />{t("loans.statusApproved")}</span>;
      case "REJECTED":
        return <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-red-500/10 text-red-400 border border-red-500/20"><XCircle className="w-3.5 h-3.5" />{t("loans.statusRejected")}</span>;
      case "UNDER_REVIEW":
        return <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-amber-500/10 text-amber-400 border border-amber-500/20"><Clock className="w-3.5 h-3.5" />{t("loans.statusUnderReview")}</span>;
      case "CANCELED_BY_CLIENT":
        return <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-gray-500/10 text-gray-400 border border-gray-500/20"><XCircle className="w-3.5 h-3.5" />Canceled by Client</span>;
      default:
        return <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-blue-500/10 text-blue-400 border border-blue-500/20"><Clock className="w-3.5 h-3.5" />{t("loans.statusPending")}</span>;
    }
  };

  const isCanceled = loan?.status === "CANCELED_BY_CLIENT" || loan?.status === "REJECTED";
  const isFinalized = loan?.status === "APPROVED" || isCanceled;
  
  // Implicitly true if the overall status implies it (fixes legacy DB state where flags weren't synced)
  const isChargeApproved = loan?.chargeApproved || loan?.status === "UNDER_REVIEW" || loan?.status === "APPROVED";
  const isChefApproved = loan?.chefApproved || loan?.status === "APPROVED";

  if (loading) return <div>Loading...</div>;
  if (!loan) return <div>Not found</div>;

  return (
    <div className="flex flex-col gap-6 max-w-5xl mx-auto pb-10">
      <div className="flex items-center justify-between">
         <div className="flex items-center gap-4">
            <button onClick={() => router.back()} className="p-2 bg-card hover:bg-[#222] border border-border-card rounded-xl transition-colors">
              <ArrowLeft className="w-5 h-5 text-muted" />
            </button>
            <h1 className="text-2xl font-bold text-foreground">
              {t("loans.applicationDetails")} #{loan.id}
            </h1>
         </div>
         <div className="flex items-center gap-3">
           {getStatusBadge(loan.status)}
         </div>
      </div>

      {/* Dual-Approval Progress Bar */}
      <div className="bg-card border border-border-card rounded-2xl p-5">
        <h3 className="text-sm font-semibold text-muted mb-4 uppercase tracking-wide">Approval Progress</h3>
        <div className="flex items-center gap-3">
          {/* Step 1: Chargé */}
          <div className={`flex-1 p-3 rounded-xl border text-center text-xs font-medium transition-colors ${
            isChargeApproved
              ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-400"
              : loan.status === "CANCELED_BY_CLIENT" || loan.status === "REJECTED"
                ? "bg-red-500/10 border-red-500/20 text-red-400"
                : "bg-muted/10 border-border-card text-muted"
          }`}>
            <ShieldCheck className="w-4 h-4 mx-auto mb-1" />
            {isChargeApproved ? "✓ Chargé Approved" : "Awaiting Chargé"}
          </div>

          <div className={`h-0.5 w-8 shrink-0 ${isChargeApproved ? "bg-emerald-500/50" : "bg-border-card"}`} />

          {/* Step 2: Chef d'Agence */}
          <div className={`flex-1 p-3 rounded-xl border text-center text-xs font-medium transition-colors ${
            isChefApproved
              ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-400"
              : loan.status === "CANCELED_BY_CLIENT" || loan.status === "REJECTED"
                ? "bg-red-500/10 border-red-500/20 text-red-400"
                : "bg-muted/10 border-border-card text-muted"
          }`}>
            <ShieldCheck className="w-4 h-4 mx-auto mb-1" />
            {isChefApproved ? "✓ Chef d'Agence Approved" : "Awaiting Chef d'Agence"}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          <div className="bg-card border border-border-card rounded-[24px] p-6">
             <h2 className="text-xl font-semibold text-foreground mb-4">{t("loans.loanInfo")}</h2>
             <div className="grid grid-cols-2 gap-y-4 text-sm">
                <div><span className="text-muted block mb-1">{t("loans.type")}</span><span className="font-medium text-white">{loan.loanType}</span></div>
                <div><span className="text-muted block mb-1">{t("loans.amount")}</span><span className="font-medium text-white">{loan.amountRequested} TND</span></div>
                <div><span className="text-muted block mb-1">{t("loans.duration")}</span><span className="font-medium text-white">{loan.durationMonths} Mos</span></div>
                <div><span className="text-muted block mb-1">{t("loans.submitted")}</span><span className="font-medium text-white">{new Date(loan.submittedAt).toLocaleString()}</span></div>
                {loan.purpose && <div className="col-span-2"><span className="text-muted block mb-1">{t("loans.purpose")}</span><span className="text-white">{loan.purpose}</span></div>}
             </div>
          </div>

          <div className="bg-card border border-border-card rounded-[24px] p-6">
             <h2 className="text-xl font-semibold text-foreground mb-4">{t("loans.financialInfo")}</h2>
             <div className="grid grid-cols-2 gap-y-4 text-sm">
                <div><span className="text-muted block mb-1">{t("loans.employmentType")}</span><span className="font-medium text-white">{loan.employmentType}</span></div>
                <div><span className="text-muted block mb-1">{t("loans.monthlyIncome")}</span><span className="font-medium text-white">{loan.monthlyIncome} TND</span></div>
                {loan.vehicleFiscalPower !== null && <div><span className="text-muted block mb-1">{t("loans.vehiclePower")}</span><span className="text-white">{loan.vehicleFiscalPower}</span></div>}
                {loan.vehicleValue !== null && <div><span className="text-muted block mb-1">{t("loans.vehicleValue")}</span><span className="text-white">{loan.vehicleValue} TND</span></div>}
                {loan.propertyValue !== null && <div><span className="text-muted block mb-1">{t("loans.propertyValue")}</span><span className="text-white">{loan.propertyValue} TND</span></div>}
             </div>
          </div>

          <div className="bg-card border border-border-card rounded-[24px] p-6">
             <h2 className="text-xl font-semibold text-foreground mb-4 flex items-center gap-2">
               <FileText className="w-5 h-5" />
               {t("loans.documents")}
             </h2>
             {requiredDocs.length === 0 && docs.length === 0 ? (
                <p className="text-sm text-muted">{t("loans.noDocuments")}</p>
              ) : (
                <div className="space-y-6">
                  {/* Checklist of all required documents */}
                  <div className="space-y-2">
                    <p className="text-xs font-semibold text-muted uppercase tracking-wider mb-3">Checklist</p>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                      {requiredDocs.map(req => {
                        const isUploaded = docs.some(d => d.docType === req);
                        return (
                          <div key={req} className={`flex items-center gap-3 px-4 py-2.5 rounded-xl border text-sm transition-colors ${
                            isUploaded ? "bg-emerald-500/5 border-emerald-500/20 text-emerald-400" : "bg-[#121212] border-border-card text-muted"
                          }`}>
                            {isUploaded ? <CheckCircle2 className="w-4 h-4" /> : <div className="w-4 h-4 rounded-full border-2 border-muted/30" />}
                            <span className="truncate">{req}</span>
                          </div>
                        );
                      })}
                    </div>
                  </div>

                  {/* List of uploaded files with download/delete actions */}
                  <div className="space-y-3 pt-4 border-t border-border-card">
                    <p className="text-xs font-semibold text-muted uppercase tracking-wider mb-3">Uploaded Files</p>
                    {docs.length === 0 ? (
                      <p className="text-xs text-muted italic">No files uploaded yet.</p>
                    ) : (
                      <ul className="space-y-3">
                        {docs.map(doc => (
                          <li key={doc.id} className="flex justify-between items-center bg-[#121212] border border-[#222] p-4 rounded-xl">
                             <div className="flex items-center gap-3">
                                <div className="p-2 bg-accent-bg rounded-lg">
                                  <File className="w-5 h-5 text-accent-blue" />
                                </div>
                                <div>
                                   <p className="font-medium text-sm text-foreground">{doc.docType}</p>
                                   <p className="text-xs text-muted truncate max-w-[250px]">{doc.fileName}</p>
                                </div>
                             </div>
                             <div className="flex items-center gap-2">
                                <button onClick={() => handleDownload(doc)} className="flex items-center gap-2 px-4 py-2 bg-accent-blue hover:bg-opacity-90 text-white rounded-lg text-xs font-semibold transition-colors">
                                   <Download className="w-4 h-4" />
                                   {t("common.download")}
                                </button>
                                <button onClick={() => handleDeleteDoc(doc)} className="p-2 text-red-400 hover:bg-red-500/10 rounded-lg transition-colors" title={t("common.delete")}>
                                   <Trash2 className="w-4 h-4" />
                                </button>
                             </div>
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                </div>
              )}
          </div>
        </div>

        <div className="space-y-6">
           {/* Quick Approval Actions */}
           {!isCanceled && (
             <div className="bg-card border border-border-card rounded-[24px] p-5 space-y-3">
               <h3 className="text-sm font-semibold text-foreground">Quick Approval</h3>

               {/* Chargé approval button */}
               {role === "CHARGE" && !isChargeApproved && (
                 <button
                   onClick={handleChargeApprove}
                   disabled={saving}
                   className="w-full py-2.5 rounded-xl bg-amber-500/10 hover:bg-amber-500/20 text-amber-400 border border-amber-500/20 font-medium text-sm flex items-center justify-center gap-2 transition-colors disabled:opacity-50"
                 >
                   <ShieldCheck className="w-4 h-4" />
                   Approve as Chargé
                 </button>
               )}

               {/* Chef d'Agence approval button – only after Chargé has approved */}
               {role === "CHEF_AGENCE" && isChargeApproved && !isChefApproved && (
                 <button
                   onClick={handleChefApprove}
                   disabled={saving}
                   className="w-full py-2.5 rounded-xl bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-400 border border-emerald-500/20 font-medium text-sm flex items-center justify-center gap-2 transition-colors disabled:opacity-50"
                 >
                   <ShieldCheck className="w-4 h-4" />
                   Final Approval (Chef d&apos;Agence)
                 </button>
               )}

               {isChargeApproved && !isChefApproved && role !== "CHEF_AGENCE" && (
                 <p className="text-xs text-muted text-center py-1">Waiting for Chef d&apos;Agence final approval</p>
               )}

               {/* Make Appointment Button – for Chargé after full approval */}
               {role === "CHARGE" && isChefApproved && (
                 <button
                   onClick={openApptModal}
                   className="w-full py-2.5 rounded-xl bg-blue-500/10 hover:bg-blue-500/20 text-blue-400 border border-blue-500/20 font-medium text-sm flex items-center justify-center gap-2 transition-colors"
                 >
                   <CalendarPlus className="w-4 h-4" />
                   Schedule Appointment for Client
                 </button>
               )}
             </div>
           )}

           {/* Status & Notes panel – SUPER_ADMIN and CHEF_AGENCE */}
           {(role === "SUPER_ADMIN" || role === "CHEF_AGENCE") && (
             <div className="bg-card border border-border-card rounded-[24px] p-6 sticky top-6">
               <h2 className="text-xl font-semibold text-foreground mb-6">{t("loans.statusUpdate")}</h2>
               <div className="space-y-4">
                  <div>
                     <label className="text-sm font-medium text-muted block mb-2">{t("loans.status")}</label>
                     <select
                       value={status}
                       onChange={(e) => setStatus(e.target.value)}
                       className="w-full bg-[#121212] border border-[#333333] rounded-xl px-4 py-3 text-white focus:outline-none focus:border-accent-blue"
                       disabled={isFinalized}
                     >
                       <option value="PENDING">{t("loans.statusPending")}</option>
                       <option value="UNDER_REVIEW">{t("loans.statusUnderReview")}</option>
                       <option value="APPROVED">{t("loans.statusApproved")}</option>
                       <option value="REJECTED">{t("loans.statusRejected")}</option>
                     </select>
                  </div>
                  <div>
                    <label className="text-sm font-medium text-muted block mb-2">{t("loans.notes")}</label>
                    <textarea
                      rows={4}
                      value={notes}
                      onChange={(e) => setNotes(e.target.value)}
                      className="w-full bg-[#121212] border border-[#333333] rounded-xl px-4 py-3 text-white focus:outline-none focus:border-accent-blue resize-none"
                      placeholder="Internal notes..."
                    />
                  </div>
                  <button
                    onClick={handleSave}
                    disabled={saving || isFinalized}
                    className="w-full py-3 rounded-xl bg-accent-blue hover:bg-opacity-90 text-white font-medium flex items-center justify-center gap-2 transition-colors disabled:opacity-50"
                  >
                    <Save className="w-5 h-5" />
                    {saving ? t("users.saving") : t("common.save")}
                  </button>
               </div>
             </div>
           )}
        </div>
      </div>

      {showApptModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm p-4">
          <div className="bg-card border border-border-card rounded-2xl p-6 w-full max-w-md">
            <h3 className="text-lg font-bold text-foreground mb-4 flex items-center gap-2">
              <CalendarPlus className="w-5 h-5 text-accent-blue" />
              Schedule Client Appointment
            </h3>
            <p className="text-sm text-muted mb-6">
              Branch and service will be automatically selected based on the client&apos;s agency.
            </p>
            <div className="space-y-4 mb-6">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-xs font-semibold text-muted block mb-1">Date</label>
                  <input
                    type="date"
                    className="w-full bg-[#121212] border border-[#333] rounded-lg px-3 py-2.5 text-sm text-white focus:outline-none focus:border-accent-blue"
                    value={apptData.date}
                    onChange={(e) => setApptData({ ...apptData, date: e.target.value })}
                  />
                </div>
                <div>
                  <label className="text-xs font-semibold text-muted block mb-1">Time</label>
                  <input
                    type="time"
                    className="w-full bg-[#121212] border border-[#333] rounded-lg px-3 py-2.5 text-sm text-white focus:outline-none focus:border-accent-blue"
                    value={apptData.time}
                    onChange={(e) => setApptData({ ...apptData, time: e.target.value })}
                  />
                </div>
              </div>
            </div>
            <div className="flex justify-end gap-3">
              <button
                onClick={() => setShowApptModal(false)}
                className="px-4 py-2 rounded-xl border border-border-card text-foreground text-sm font-medium hover:bg-[#222] transition-colors"
                disabled={saving}
              >
                Cancel
              </button>
              <button
                onClick={handleCreateAppt}
                className="px-4 py-2 rounded-xl bg-accent-blue hover:bg-opacity-90 text-white text-sm font-medium transition-colors"
                disabled={saving}
              >
                {saving ? "Scheduling..." : "Confirm Appointment"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
