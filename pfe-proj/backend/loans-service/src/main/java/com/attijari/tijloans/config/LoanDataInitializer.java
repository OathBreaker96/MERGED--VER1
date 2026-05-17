package com.attijari.tijloans.config;

import com.attijari.tijloans.entity.LoanType;
import com.attijari.tijloans.entity.LoanRequiredDoc;
import com.attijari.tijloans.repository.LoanRequiredDocRepository;
import com.attijari.tijloans.repository.LoanTypeRepository;
import org.springframework.boot.CommandLineRunner;
import org.springframework.stereotype.Component;

import java.util.List;

@Component
public class LoanDataInitializer implements CommandLineRunner {

    private final LoanTypeRepository loanTypeRepo;
    private final LoanRequiredDocRepository reqDocRepo;

    public LoanDataInitializer(LoanTypeRepository loanTypeRepo, LoanRequiredDocRepository reqDocRepo) {
        this.loanTypeRepo = loanTypeRepo;
        this.reqDocRepo = reqDocRepo;
    }

    @Override
    public void run(String... args) throws Exception {
        initLoanTypes();
        initRequiredDocs();
    }

    private void initLoanTypes() {
        if (loanTypeRepo.count() > 0) return;

        saveLoanType("CREDEX", "Briefcase", "CREDEX", 0.07, 50000.0, 36, false, false,
                "50,000 TND", "Up to 3 years",
                List.of("Study commission (~2%)", "Max duration 36 months", "Mandatory Assuremprunt (Life Insurance)"),
                "Immediate liquidity for personal projects, medical emergencies, or travel.",
                "10,000 TND to 20,000 TND max.", "Up to 36 Months.", "TMM + 7.0%.",
                null,
                List.of("Requires 'Attestation de travail' confirming permanent status (Titularisation).", "Life insurance (Assuremprunt) is mandatory.")
        );

        saveLoanType("TAKSIT", "Briefcase", "TAKSIT", 0.07, 20000.0, 84, false, false,
                "20,000 TND", "Up to 7 years",
                List.of("Point-of-sale financing (up to 84 months)", "Partner networks: Mytek, Global Net, Agora, Ooredoo"),
                "100% Point-of-sale financing for appliances, furniture, and IT.",
                "Up to 100% of the pro-forma invoice.", "Up to 84 months (7 years) for certain high-end assets.", "TMM + 7.0%.",
                "Valid only with partners like Mytek, Global Net, Agora, Ooredoo, etc.",
                List.of("Requires a pro-forma invoice from the partner.", "3 months of bank statements.")
        );

        saveLoanType("ETUDES", "GraduationCap", "ETUDES", 0.07, 30000.0, 60, false, false,
                "30,000 TND", "Up to 5 years",
                List.of("Proof of enrollment required"),
                "Standard loan facility.",
                "Subject to approval.", "Varies", "TMM + 7.0%",
                null,
                List.of()
        );

        saveLoanType("AUTO_NEUF", "Car", "AUTO_NEUF", 0.06, 150000.0, 84, true, false,
                "150,000 TND", "Up to 7 years",
                List.of("Limits tied to Fiscal Horsepower (CV)", "Min self-financing 20%"),
                "Financing for new and used vehicles based on Fiscal Horsepower (CV).",
                "4 CV: Up to 80% (Max 50k TND) | 5-8 CV: Up to 60% (Max 50k TND) | 9+ CV: Up to 30% (Max 50k TND).", "Up to 7 Years (84 months).", "TMM + 5.0% to TMM + 7.0%.",
                null,
                List.of("Used cars require a technical inspection and a copy of the 'Carte Grise'.", "Comprehensive Auto Insurance is mandatory.")
        );

        saveLoanType("AUTO_OCCASION", "Car", "AUTO_OCCASION", 0.06, 100000.0, 60, true, false,
                "100,000 TND", "Up to 5 years",
                List.of("Requires technical inspection report", "Subject to vehicle age/CV limits"),
                "Financing for new and used vehicles based on Fiscal Horsepower (CV).",
                "4 CV: Up to 80% (Max 50k TND) | 5-8 CV: Up to 60% (Max 50k TND) | 9+ CV: Up to 30% (Max 50k TND).", "Up to 7 Years (84 months).", "TMM + 5.0% to TMM + 7.0%.",
                null,
                List.of("Used cars require a technical inspection and a copy of the 'Carte Grise'.", "Comprehensive Auto Insurance is mandatory.")
        );

        saveLoanType("MELKI", "Home", "MELKI", 0.04, null, 240, false, true,
                "No Limit", "Up to 20 years",
                List.of("20% self-financing required", "Max 80% coverage", "Optional 3-month grace period"),
                "Financing for the acquisition of a completed new or old housing unit (or construction/land).",
                "Up to 80% of the total acquisition cost (including fees). Requires 20% self-financing.", "Up to 25 Years. Includes an optional 3-month grace period.", "TMM + 3.0% to TMM + 5.0%.",
                null,
                List.of("Requires a 'Promesse de Vente' (Promise of Sale) and a clear 'Titre Foncier' (Title Deed).", "Fire insurance (Assurance Incendie) is mandatory.")
        );

        saveLoanType("BINAA", "Building", "BINAA", 0.04, null, 240, false, true,
                "No Limit", "Up to 20 years",
                List.of("Requires Building Permit (Autorisation de bâtir)", "Disbursements by tranches"),
                "Financing for the acquisition of a completed new or old housing unit (or construction/land).",
                "Up to 80% of the total acquisition cost (including fees). Requires 20% self-financing.", "Up to 25 Years. Includes an optional 3-month grace period.", "TMM + 3.0% to TMM + 5.0%.",
                null,
                List.of("Requires a 'Promesse de Vente' (Promise of Sale) and a clear 'Titre Foncier' (Title Deed).", "Fire insurance (Assurance Incendie) is mandatory.")
        );

        saveLoanType("ARDHI", "Map", "ARDHI", 0.04, null, 180, false, true,
                "80% of Land Value", "Up to 15 years",
                List.of("Max 80% of Land Value"),
                "Financing for the acquisition of a completed new or old housing unit (or construction/land).",
                "Up to 80% of the total acquisition cost (including fees). Requires 20% self-financing.", "Up to 25 Years. Includes an optional 3-month grace period.", "TMM + 3.0% to TMM + 5.0%.",
                null,
                List.of("Requires a 'Promesse de Vente' (Promise of Sale) and a clear 'Titre Foncier' (Title Deed).", "Fire insurance (Assurance Incendie) is mandatory.")
        );

        saveLoanType("PREMIER_LOGEMENT", "Home", "PREMIER_LOGEMENT", 0.04, 220000.0, 300, false, true,
                "FOPROLOS Rules", "Up to 25 years",
                List.of("Max property value 220,000 TND (excl. VAT)", "State provides 0% interest loan for 20% self-financing"),
                "State-sponsored initiative for middle-income families buying their first home.",
                "Property must be at least S+2 and cannot exceed 220,000 TND (excluding VAT).", "Up to 25 Years.", "Bank finances 80%. State finances 20% self-financing at 0% interest.",
                null,
                List.of("Strict income limits relative to the minimum wage apply.")
        );

        saveLoanType("DARI_FI_BLEDI", "Landmark", "DARI_FI_BLEDI", 0.04, 1000000.0, 240, false, true,
                "Up to 1M TND", "Up to 20 years",
                List.of("Requires CDI contract", "Minimum income 2,500 EUR for 80% financing"),
                "Specialized remote financing for Tunisians Residing Abroad (TRE).",
                "Uncapped, determined by repayment capacity. Up to 80% financing if holding specific Packs.", "Up to 20 Years.", "TMM + 3.0% to TMM + 5.0%.",
                null,
                List.of("Requires a CDI (Permanent Contract) in the foreign jurisdiction.", "Minimum income of 2,500 EUR required for the 80% financing tier.")
        );

    }

    private void saveLoanType(String code, String icon, String tKey, Double margin, Double maxAmt, Integer maxDur,
                              boolean showVeh, boolean showProp,
                              String catMaxAmt, String catDur,
                              List<String> feats,
                              String desc, String lim,
                              String durTxt, String rate,
                              String part, List<String> reqs) {
        LoanType lt = new LoanType();
        lt.setCode(code);
        lt.setIcon(icon);
        lt.setTranslationKey(tKey);
        lt.setMargin(margin);
        lt.setMaxAmountAllowed(maxAmt);
        lt.setMaxDurationAllowed(maxDur);
        lt.setShowVehicle(showVeh);
        lt.setShowProperty(showProp);
        lt.setCatalogMaxAmount(catMaxAmt);
        lt.setCatalogDuration(catDur);
        lt.setFeatures(feats);
        lt.setDescription(desc);
        lt.setLimitsText(lim);
        lt.setDurationText(durTxt);
        lt.setInterestRateText(rate);
        lt.setPartners(part);
        lt.setRequirements(reqs);
        loanTypeRepo.save(lt);
    }

    private void initRequiredDocs() {
        seedRequiredDocs("CREDEX", List.of("CIN (ID Card)", "Last 3 Payslips (3 Fiches de paie)", "Employment Certificate (Attestation de travail)", "Utility Bill (Facture STEG/SONEDE)"));
        seedRequiredDocs("TAKSIT", List.of("CIN (ID Card)", "Pro-forma Invoice (Facture Pro-forma)", "Last 3 Payslips (3 Fiches de paie)"));
        seedRequiredDocs("ETUDES", List.of("CIN (ID Card)", "Proof of Enrollment (Attestation d'inscription)", "Last 3 Payslips (3 Fiches de paie)"));
        seedRequiredDocs("AUTO_NEUF", List.of("CIN (ID Card)", "Last 3 Payslips (3 Fiches de paie)", "Vehicle Quote (Devis Voiture)"));
        seedRequiredDocs("AUTO_OCCASION", List.of("CIN (ID Card)", "Last 3 Payslips (3 Fiches de paie)", "Vehicle Registration (Carte grise)", "Technical Inspection (Visite technique)"));
        seedRequiredDocs("MELKI", List.of("CIN (ID Card)", "Last 3 Payslips (3 Fiches de paie)", "Promise of Sale (Promesse de vente)", "Title Deed (Titre Foncier)"));
        seedRequiredDocs("BINAA", List.of("CIN (ID Card)", "Last 3 Payslips (3 Fiches de paie)", "Title Deed (Titre Foncier)", "Building Permit (Autorisation de bâtir)"));
        seedRequiredDocs("ARDHI", List.of("CIN (ID Card)", "Last 3 Payslips (3 Fiches de paie)", "Promise of Sale (Promesse de vente)"));
        seedRequiredDocs("PREMIER_LOGEMENT", List.of("CIN (ID Card)", "Last 3 Payslips (3 Fiches de paie)", "Tax Declaration (Déclaration d'impôts)", "Promise of Sale (Promesse de vente)"));
        seedRequiredDocs("DARI_FI_BLEDI", List.of("CIN (ID Card)", "Last 3 Payslips (3 Fiches de paie)", "Permanent Contract (CDI)", "Promise of Sale (Promesse de vente)"));
    }

    private void seedRequiredDocs(String loanType, List<String> docs) {
        for (String docName : docs) {
            if (!reqDocRepo.existsByLoanTypeAndDocName(loanType, docName)) {
                LoanRequiredDoc doc = new LoanRequiredDoc();
                doc.setLoanType(loanType);
                doc.setDocName(docName);
                reqDocRepo.save(doc);
            }
        }
    }
}
