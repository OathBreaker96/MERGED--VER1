"use client";

import React, { useState, useEffect } from "react";
import { useLanguage } from "@/contexts/LanguageContext";
import { fetchLoanTypeByCode, ApiLoanType } from "@/lib/api";
import { getEducationalContent } from "@/data/loanProducts";
import { Percent, Clock, Target, CheckCircle2, Building, ShieldCheck, ArrowRight, ArrowLeft, Loader2 } from "lucide-react";
import { en } from "@/translations/en";
import { fr } from "@/translations/fr";

type Props = {
  loanType: string;
  onNext: () => void;
  onBack: () => void;
};

export function ProductDetailsPage({ loanType, onNext, onBack }: Props) {
  const { language } = useLanguage();
  const t = language === 'en' ? en.credit : fr.credit;
  
  const [product, setProduct] = useState<ApiLoanType | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchLoanTypeByCode(loanType)
      .then(setProduct)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [loanType, language]);

  // Educational content is now served from frontend static data
  const edu = getEducationalContent(language);

  if (loading) {
    return <div className="flex justify-center p-12"><Loader2 className="w-8 h-8 animate-spin text-primary" /></div>;
  }

  if (!product) return <div className="text-white text-center py-12">Product Not Found</div>;

  return (
    <div className="flex flex-col gap-8 w-full">
      {/* Header Card */}
      <div className="bg-card border border-border-card rounded-[24px] p-8 relative overflow-hidden">
        <div className="absolute top-0 right-0 p-12 opacity-5 pointer-events-none">
           <Building className="w-64 h-64" />
        </div>
        <div className="relative z-10">
          <h2 className="text-3xl font-bold text-white mb-3">
             {t.loanTypes[product.translationKey as keyof typeof t.loanTypes] || product.translationKey}
          </h2>
          <p className="text-lg text-muted max-w-2xl">{product.description}</p>
        </div>
      </div>

      {/* Specifications Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-[#121212] border border-[#333333] rounded-2xl p-6">
           <div className="flex items-center gap-3 mb-2 text-primary">
             <Target className="w-5 h-5" />
             <h4 className="font-semibold">{language === 'en' ? "Limits / Amount" : "Limites / Montant"}</h4>
           </div>
           <p className="text-sm text-white font-medium">{product.limitsText}</p>
        </div>
        <div className="bg-[#121212] border border-[#333333] rounded-2xl p-6">
           <div className="flex items-center gap-3 mb-2 text-primary">
             <Clock className="w-5 h-5" />
             <h4 className="font-semibold">{language === 'en' ? "Max Duration" : "Durée Max."}</h4>
           </div>
           <p className="text-sm text-white font-medium">{product.durationText}</p>
        </div>
        <div className="bg-[#121212] border border-[#333333] rounded-2xl p-6">
           <div className="flex items-center gap-3 mb-2 text-primary">
             <Percent className="w-5 h-5" />
             <h4 className="font-semibold">{language === 'en' ? "Interest Rate" : "Taux d'Intérêt"}</h4>
           </div>
           <p className="text-sm text-white font-medium">{product.interestRateText}</p>
        </div>
      </div>

      {/* Specific Requirements & Partners */}
      <div className="bg-emerald-500/5 border border-emerald-500/20 rounded-[24px] p-8">
         <h3 className="text-xl font-bold text-emerald-500 mb-6 flex items-center gap-2">
            <CheckCircle2 className="w-6 h-6" />
            {language === 'en' ? "Specific Requirements & Criteria" : "Exigences & Critères Spécifiques"}
         </h3>
         
         <ul className="space-y-3">
           {product.requirements.map((req: string, idx: number) => (
             <li key={idx} className="flex items-start gap-3">
               <div className="bg-emerald-500/20 p-1 rounded-full mt-0.5">
                  <div className="w-1.5 h-1.5 bg-emerald-500 rounded-full" />
               </div>
               <span className="text-emerald-100">{req}</span>
             </li>
           ))}
         </ul>
         
         {product.partners && (
            <div className="mt-6 pt-6 border-t border-emerald-500/20">
               <span className="font-bold text-emerald-400 block mb-1">
                 {language === 'en' ? "Partner Networks:" : "Réseaux Partenaires :"}
               </span>
               <span className="text-sm text-emerald-200">{product.partners}</span>
            </div>
         )}
      </div>

      {/* Educational Block: How it's calculated — now from frontend static data */}
      <div className="bg-card border border-border-card rounded-[24px] p-8">
         <h3 className="text-xl font-bold text-white mb-6 flex items-center gap-2">
           <ShieldCheck className="w-6 h-6 text-primary" />
           {edu.title}
         </h3>

         <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
            {Object.values(edu.blocks).map((block, idx) => (
              <div key={idx} className="space-y-2">
                 <h4 className="text-primary font-semibold text-sm uppercase tracking-wide">{block.title}</h4>
                 <p className="text-sm text-muted leading-relaxed">{block.content}</p>
              </div>
            ))}
         </div>
      </div>

      {/* Footer Actions */}
      <div className="flex justify-between items-center py-6 border-t border-[#333333]">
         <button
            onClick={onBack}
            className="flex items-center gap-2 px-6 py-3 rounded-full border border-[#333333] hover:bg-[#333333] text-white font-medium transition-colors"
         >
            <ArrowLeft className="w-4 h-4" />
            {t.back || "Back"}
         </button>
         <button
            onClick={onNext}
            className="flex items-center gap-2 px-8 py-3 rounded-full bg-primary hover:bg-primary/90 text-white font-medium transition-all shadow-lg shadow-primary/25"
         >
            {language === 'en' ? "Simulate & Apply" : "Simuler & Postuler"}
            <ArrowRight className="w-4 h-4" />
         </button>
      </div>
    </div>
  );
}
