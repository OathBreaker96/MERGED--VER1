package com.attijari.tijloans.controller;

import com.attijari.tijloans.dto.LoanRequiredDocDto;
import com.attijari.tijloans.entity.LoanRequiredDoc;
import com.attijari.tijloans.repository.LoanRequiredDocRepository;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * Admin-only controller for managing required document templates per loan type.
 * Accessible only to SUPER_ADMIN via the admin dashboard.
 *
 * Routes (all under gateway /api/admin/loans/required-docs):
 *   GET    /api/admin/loans/required-docs/{loanType}          → list all docs (system + custom)
 *   POST   /api/admin/loans/required-docs/{loanType}          → add a custom doc
 *   DELETE /api/admin/loans/required-docs/{loanType}/{docId}  → remove a custom doc (system docs are protected)
 */
@RestController
@RequestMapping("/api/admin/loans/required-docs")
@PreAuthorize("hasRole('SUPER_ADMIN')")
public class AdminLoanRequiredDocController {

    private static final Set<String> VALID_LOAN_TYPES = Set.of(
            "CREDEX", "TAKSIT", "ETUDES", "RACHAT",
            "AUTO_NEUF", "AUTO_OCCASION",
            "MELKI", "BINAA", "ARDHI", "PREMIER_LOGEMENT", "DARI_FI_BLEDI"
    );

    private final LoanRequiredDocRepository repo;

    public AdminLoanRequiredDocController(LoanRequiredDocRepository repo) {
        this.repo = repo;
    }

    // GET /api/admin/loans/required-docs/{loanType}
    // Returns ALL docs for this loan type: system defaults + admin-added
    @GetMapping("/{loanType}")
    public ResponseEntity<?> listDocs(@PathVariable String loanType) {
        if (!VALID_LOAN_TYPES.contains(loanType))
            return ResponseEntity.badRequest().body(Map.of("message", "Unknown loan type: " + loanType));

        List<LoanRequiredDocDto> docs = repo.findByLoanTypeOrderByIsSystemDescCreatedAtAsc(loanType)
                .stream()
                .map(d -> new LoanRequiredDocDto(d.getId(), d.getLoanType(), d.getDocName(), d.isSystem(), d.getCreatedAt()))
                .toList();
        return ResponseEntity.ok(docs);
    }

    // POST /api/admin/loans/required-docs/{loanType}
    // Body: { "docName": "National ID" }
    @PostMapping("/{loanType}")
    public ResponseEntity<?> addDoc(@PathVariable String loanType,
                                    @RequestBody Map<String, String> body) {
        if (!VALID_LOAN_TYPES.contains(loanType))
            return ResponseEntity.badRequest().body(Map.of("message", "Unknown loan type: " + loanType));

        String docName = body.getOrDefault("docName", "").trim();
        if (docName.isEmpty())
            return ResponseEntity.badRequest().body(Map.of("message", "docName is required"));
        if (docName.length() > 100)
            return ResponseEntity.badRequest().body(Map.of("message", "docName must be 100 chars or fewer"));

        if (repo.existsByLoanTypeAndDocName(loanType, docName))
            return ResponseEntity.badRequest().body(Map.of("message", "Document already exists for this loan type"));

        LoanRequiredDoc doc = new LoanRequiredDoc();
        doc.setLoanType(loanType);
        doc.setDocName(docName);
        doc.setSystem(false); // admin-created, not a system default
        doc = repo.save(doc);

        return ResponseEntity.ok(new LoanRequiredDocDto(doc.getId(), doc.getLoanType(), doc.getDocName(), doc.isSystem(), doc.getCreatedAt()));
    }

    // DELETE /api/admin/loans/required-docs/{loanType}/{docId}
    // System documents (is_system = true) cannot be deleted
    @DeleteMapping("/{loanType}/{docId}")
    public ResponseEntity<?> deleteDoc(@PathVariable String loanType, @PathVariable Long docId) {
        LoanRequiredDoc doc = repo.findById(docId).orElse(null);
        if (doc == null || !doc.getLoanType().equals(loanType))
            return ResponseEntity.notFound().build();
        if (doc.isSystem())
            return ResponseEntity.badRequest().body(Map.of("message", "System documents cannot be deleted"));
        repo.delete(doc);
        return ResponseEntity.noContent().build();
    }
}
