"use client";

import React, { useState, useEffect } from "react";
import { useLanguage } from "@/contexts/LanguageContext";
import { Briefcase, Car, Home, Building, GraduationCap, Map, Landmark, Loader2 } from "lucide-react";
import { fetchLoanTypes, ApiLoanType } from "@/lib/api";

const iconMap: Record<string, React.ReactNode> = {
  Briefcase: <Briefcase className="w-8 h-8 text-primary" />,
  Car: <Car className="w-8 h-8 text-indigo-500" />,
  Home: <Home className="w-8 h-8 text-violet-500" />,
  Building: <Building className="w-8 h-8 text-orange-500" />,
  GraduationCap: <GraduationCap className="w-8 h-8 text-blue-500" />,
  Map: <Map className="w-8 h-8 text-yellow-600" />,
  Landmark: <Landmark className="w-8 h-8 text-sky-500" />
};

import { en } from "@/translations/en";
import { fr } from "@/translations/fr";

export function LoanCatalog({ onSelect }: { onSelect: (id: string) => void }) {
  const { language } = useLanguage();
  const t = language === 'en' ? en.credit : fr.credit;

  const [loanTypes, setLoanTypes] = useState<ApiLoanType[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchLoanTypes()
      .then(setLoanTypes)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="flex justify-center p-12"><Loader2 className="w-8 h-8 animate-spin text-primary" /></div>;
  }

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
      {loanTypes.map((loan) => {
        const icon = iconMap[loan.icon] || <Briefcase className="w-8 h-8 text-primary" />;

        return (
          <div
            key={loan.code}
            className="bg-card border border-border-card rounded-[24px] p-6 hover:border-primary cursor-pointer transition-all hover:shadow-lg group flex flex-col h-full"
            onClick={() => onSelect(loan.code)}
          >
            <div className="flex flex-col items-center text-center gap-4 mb-4">
              <div className="bg-[#121212] p-4 rounded-2xl group-hover:bg-primary/10 transition-colors">
                {icon}
              </div>
              <h3 className="text-xl font-bold text-foreground">
                {t.loanTypes[loan.translationKey as keyof typeof t.loanTypes] || loan.translationKey}
              </h3>
              <div className="text-sm text-muted space-y-1">
                <p><strong>Max Amount:</strong> {loan.catalogMaxAmount}</p>
                <p><strong>Duration:</strong> {loan.catalogDuration}</p>
              </div>
            </div>

            <div className="mt-auto pt-4 border-t border-[#333333]">
              <p className="text-xs font-semibold text-primary mb-2 uppercase tracking-wide">Key Information</p>
              <ul className="text-xs text-muted text-left space-y-1.5 list-disc list-inside">
                {loan.features.map((f: string, idx: number) => (
                  <li key={idx} className="leading-relaxed">{f}</li>
                ))}
              </ul>
            </div>
          </div>
        );
      })}
    </div>
  );
}
