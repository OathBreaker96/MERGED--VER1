package com.attijari.tijloans.controller;

import com.attijari.tijloans.dto.*;
import com.attijari.tijloans.entity.LoanApplication;
import com.attijari.tijloans.entity.LoanDocument;
import com.attijari.tijloans.entity.UserRef;
import com.attijari.tijloans.repository.LoanApplicationRepository;
import com.attijari.tijloans.repository.LoanDocumentRepository;
import com.attijari.tijloans.repository.UserRefRepository;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.validation.Valid;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.core.userdetails.UserDetails;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.stream.Collectors;

@RestController
@RequestMapping("/api/admin/loans")
public class AdminLoanController {

    private static final Set<String> VALID_STATUSES = Set.of(
            "PENDING", "UNDER_REVIEW", "APPROVED", "REJECTED", "CANCELED_BY_CLIENT");

    private final LoanApplicationRepository loanRepo;
    private final LoanDocumentRepository docRepo;
    private final UserRefRepository userRefRepository;

    public AdminLoanController(LoanApplicationRepository loanRepo,
                               LoanDocumentRepository docRepo,
                               UserRefRepository userRefRepository) {
        this.loanRepo = loanRepo;
        this.docRepo = docRepo;
        this.userRefRepository = userRefRepository;
    }

    // ─────────────────────────────────────────────
    //  GET /api/admin/loans  — list all applications
    // ─────────────────────────────────────────────
    @GetMapping
    @PreAuthorize("hasAnyRole('SUPER_ADMIN', 'CHEF_AGENCE', 'CHARGE')")
    public ResponseEntity<List<LoanApplicationDto>> getAllApplications(
            @AuthenticationPrincipal UserDetails userDetails,
            HttpServletRequest request) {
        Long agencyId = (Long) request.getAttribute("jwtAgencyId");

        List<LoanApplication> apps = loanRepo.findAllByOrderBySubmittedAtDesc()
                .stream()
                .filter(a -> !"DRAFT".equals(a.getStatus()))
                .collect(Collectors.toList());

        if (agencyId != null) {
            Map<Long, UserRef> usersById = userRefRepository.findAll().stream()
                    .collect(Collectors.toMap(UserRef::getId, u -> u));
            apps = apps.stream().filter(a -> {
                UserRef u = usersById.get(a.getUserId());
                return u != null && agencyId.equals(u.getMasterAgencyId());
            }).toList();
        }

        return ResponseEntity.ok(apps.stream().map(this::toDto).toList());
    }

    // ─────────────────────────────────────────────
    //  GET /api/admin/loans/{id}
    // ─────────────────────────────────────────────
    @GetMapping("/{id}")
    @PreAuthorize("hasAnyRole('SUPER_ADMIN', 'CHEF_AGENCE', 'CHARGE')")
    public ResponseEntity<?> getApplication(@PathVariable Long id,
                                            HttpServletRequest request) {
        Long agencyId = (Long) request.getAttribute("jwtAgencyId");
        LoanApplication app = loanRepo.findById(id).orElse(null);
        if (app == null) return ResponseEntity.notFound().build();

        // Agency check for non-SUPER_ADMIN
        if (agencyId != null) {
            UserRef u = userRefRepository.findById(app.getUserId()).orElse(null);
            if (u == null || !agencyId.equals(u.getMasterAgencyId())) {
                return ResponseEntity.status(403).build();
            }
        }
        return ResponseEntity.ok(toDto(app));
    }

    // ─────────────────────────────────────────────
    //  GET /api/admin/loans/{id}/documents  — list docs
    // ─────────────────────────────────────────────
    @GetMapping("/{id}/documents")
    @PreAuthorize("hasAnyRole('SUPER_ADMIN', 'CHEF_AGENCE', 'CHARGE')")
    public ResponseEntity<?> getDocuments(@PathVariable Long id,
                                          HttpServletRequest request) {
        Long agencyId = (Long) request.getAttribute("jwtAgencyId");
        LoanApplication app = loanRepo.findById(id).orElse(null);
        if (app == null) return ResponseEntity.notFound().build();

        if (agencyId != null) {
            UserRef u = userRefRepository.findById(app.getUserId()).orElse(null);
            if (u == null || !agencyId.equals(u.getMasterAgencyId())) {
                return ResponseEntity.status(403).build();
            }
        }
        List<LoanDocument> docs = docRepo.findByLoanApplication_IdOrderByUploadedAtDesc(id);
        return ResponseEntity.ok(docs.stream().map(this::toDocDto).toList());
    }

    // ─────────────────────────────────────────────
    //  GET /api/admin/loans/{id}/documents/{docId}/download
    // ─────────────────────────────────────────────
    @GetMapping("/{id}/documents/{docId}/download")
    @PreAuthorize("hasAnyRole('SUPER_ADMIN', 'CHEF_AGENCE', 'CHARGE')")
    public ResponseEntity<byte[]> downloadDocument(
            @PathVariable Long id,
            @PathVariable Long docId) {
        LoanDocument doc = docRepo.findById(docId).orElse(null);
        if (doc == null || !doc.getLoanApplication().getId().equals(id))
            return ResponseEntity.notFound().build();
        String ct = doc.getContentType() != null ? doc.getContentType() : "application/octet-stream";
        return ResponseEntity.ok()
                .contentType(MediaType.parseMediaType(ct))
                .header(HttpHeaders.CONTENT_DISPOSITION, "attachment; filename=\"" + doc.getFileName() + "\"")
                .body(doc.getFileData());
    }

    // ─────────────────────────────────────────────
    //  DELETE /api/admin/loans/{id}/documents/{docId}
    // ─────────────────────────────────────────────
    @DeleteMapping("/{id}/documents/{docId}")
    @PreAuthorize("hasAnyRole('SUPER_ADMIN', 'CHEF_AGENCE', 'CHARGE')")
    public ResponseEntity<?> deleteDocument(@PathVariable Long id, @PathVariable Long docId) {
        LoanDocument doc = docRepo.findById(docId).orElse(null);
        if (doc == null || !doc.getLoanApplication().getId().equals(id))
            return ResponseEntity.notFound().build();
        docRepo.delete(doc);
        return ResponseEntity.noContent().build();
    }

    // ─────────────────────────────────────────────
    //  POST /api/admin/loans/{id}/charge-approve
    //  Only CHARGE can call this. Sets chargeApproved=true, moves to UNDER_REVIEW.
    // ─────────────────────────────────────────────
    @PostMapping("/{id}/charge-approve")
    @PreAuthorize("hasRole('CHARGE')")
    public ResponseEntity<?> chargeApprove(@PathVariable Long id,
                                            HttpServletRequest request) {
        Long agencyId = (Long) request.getAttribute("jwtAgencyId");
        LoanApplication app = loanRepo.findById(id).orElse(null);
        if (app == null) return ResponseEntity.notFound().build();
        if (agencyId != null) {
            UserRef u = userRefRepository.findById(app.getUserId()).orElse(null);
            if (u == null || !agencyId.equals(u.getMasterAgencyId())) return ResponseEntity.status(403).build();
        }
        if (app.isChargeApproved()) {
            return ResponseEntity.badRequest().body(Map.of("message", "Loan already approved by Chargé"));
        }
        if ("REJECTED".equals(app.getStatus()) || "CANCELED_BY_CLIENT".equals(app.getStatus())) {
            return ResponseEntity.badRequest().body(Map.of("message", "Cannot approve a rejected or canceled loan"));
        }
        app.setChargeApproved(true);
        app.setStatus("UNDER_REVIEW");
        app = loanRepo.save(app);
        return ResponseEntity.ok(toDto(app));
    }

    // ─────────────────────────────────────────────
    //  POST /api/admin/loans/{id}/chef-approve
    //  Only CHEF_AGENCE can call this. Requires chargeApproved=true first.
    // ─────────────────────────────────────────────
    @PostMapping("/{id}/chef-approve")
    @PreAuthorize("hasRole('CHEF_AGENCE')")
    public ResponseEntity<?> chefApprove(@PathVariable Long id,
                                          HttpServletRequest request) {
        Long agencyId = (Long) request.getAttribute("jwtAgencyId");
        LoanApplication app = loanRepo.findById(id).orElse(null);
        if (app == null) return ResponseEntity.notFound().build();
        if (agencyId != null) {
            UserRef u = userRefRepository.findById(app.getUserId()).orElse(null);
            if (u == null || !agencyId.equals(u.getMasterAgencyId())) return ResponseEntity.status(403).build();
        }
        if (!app.isChargeApproved()) {
            return ResponseEntity.badRequest().body(Map.of("message", "Chargé must approve first before Chef d'Agence can finalize"));
        }
        if (app.isChefApproved()) {
            return ResponseEntity.badRequest().body(Map.of("message", "Loan already fully approved"));
        }
        if ("REJECTED".equals(app.getStatus()) || "CANCELED_BY_CLIENT".equals(app.getStatus())) {
            return ResponseEntity.badRequest().body(Map.of("message", "Cannot approve a rejected or canceled loan"));
        }
        app.setChefApproved(true);
        app.setStatus("APPROVED");
        app = loanRepo.save(app);
        return ResponseEntity.ok(toDto(app));
    }

    // ─────────────────────────────────────────────
    //  PATCH /api/admin/loans/{id}/status
    // ─────────────────────────────────────────────
    @PatchMapping("/{id}/status")
    @PreAuthorize("hasAnyRole('SUPER_ADMIN', 'CHEF_AGENCE', 'CHARGE')")
    public ResponseEntity<?> updateStatus(
            @PathVariable Long id,
            @Valid @RequestBody LoanApplicationUpdateStatusRequest req,
            HttpServletRequest request) {
        Long agencyId = (Long) request.getAttribute("jwtAgencyId");
        String jwtRole = (String) request.getAttribute("jwtRole");
        if (!VALID_STATUSES.contains(req.status()))
            return ResponseEntity.badRequest().body(Map.of("message", "Invalid status: " + req.status()));
        LoanApplication app = loanRepo.findById(id).orElse(null);
        if (app == null) return ResponseEntity.notFound().build();

        if (agencyId != null) {
            UserRef u = userRefRepository.findById(app.getUserId()).orElse(null);
            if (u == null || !agencyId.equals(u.getMasterAgencyId())) {
                return ResponseEntity.status(403).build();
            }
        }
        // Enforce: only SUPER_ADMIN can bypass the approval chain via status dropdown.
        // CHEF_AGENCE can set APPROVED only if chargeApproved is already true.
        if ("APPROVED".equals(req.status()) && !"SUPER_ADMIN".equals(jwtRole)) {
            if (!app.isChargeApproved()) {
                return ResponseEntity.badRequest().body(Map.of("message", "Chargé must approve before final approval can be set"));
            }
        }
        
        // Sync boolean flags if manually updated via the dropdown
        if ("UNDER_REVIEW".equals(req.status())) {
            app.setChargeApproved(true);
        } else if ("APPROVED".equals(req.status())) {
            app.setChargeApproved(true);
            app.setChefApproved(true);
        }
        
        app.setStatus(req.status());
        if (req.adminNotes() != null) app.setAdminNotes(req.adminNotes());
        app = loanRepo.save(app);
        return ResponseEntity.ok(toDto(app));
    }

    // ─── helpers ───────────────────────────────────

    private LoanApplicationDto toDto(LoanApplication a) {
        String userName = userRefRepository.findById(a.getUserId())
                .map(u -> u.getFullName()).orElse(null);
        int docCount = docRepo.findByLoanApplication_IdOrderByUploadedAtDesc(a.getId()).size();
        return new LoanApplicationDto(
                a.getId(), a.getUserId(), userName, a.getLoanType(),
                a.getAmountRequested(), a.getDurationMonths(), a.getPurpose(),
                a.getEmploymentType(), a.getMonthlyIncome(),
                a.getVehicleFiscalPower(), a.getVehicleValue(), a.getPropertyValue(),
                a.getStatus(), a.getAdminNotes(), a.getSubmittedAt(), a.getUpdatedAt(),
                docCount, a.isChargeApproved(), a.isChefApproved()
        );
    }

    private LoanDocumentDto toDocDto(LoanDocument d) {
        return new LoanDocumentDto(d.getId(), d.getLoanApplication().getId(),
                d.getDocType(), d.getFileName(), d.getContentType(), d.getUploadedAt());
    }
}
