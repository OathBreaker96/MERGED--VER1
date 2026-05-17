package com.attijari.tijloans.controller;

import com.attijari.tijloans.dto.*;
import com.attijari.tijloans.entity.LoanApplication;
import com.attijari.tijloans.entity.LoanDocument;
import com.attijari.tijloans.repository.LoanApplicationRepository;
import com.attijari.tijloans.repository.LoanDocumentRepository;
import com.attijari.tijloans.repository.LoanRequiredDocRepository;
import com.attijari.tijloans.repository.UserRefRepository;
import com.attijari.tijloans.security.JwtUtil;
import io.jsonwebtoken.Claims;
import jakarta.validation.Valid;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.util.List;
import java.util.Map;
import java.util.Set;

@RestController
@RequestMapping("/api/user/loans")
public class UserLoanController {

    private static final Set<String> VALID_LOAN_TYPES = Set.of(
            "CREDEX", "TAKSIT", "ETUDES", "RACHAT",
            "AUTO_NEUF", "AUTO_OCCASION",
            "MELKI", "BINAA", "ARDHI", "PREMIER_LOGEMENT", "DARI_FI_BLEDI");

    private static final Set<String> VALID_EMPLOYMENT_TYPES = Set.of(
            "PUBLIC", "PRIVATE", "RETIREE", "LIBERAL", "TRE");

    private final LoanApplicationRepository loanRepo;
    private final LoanDocumentRepository docRepo;
    private final UserRefRepository userRefRepository;
    private final LoanRequiredDocRepository requiredDocRepo;
    private final JwtUtil jwtUtil;

    public UserLoanController(LoanApplicationRepository loanRepo,
            LoanDocumentRepository docRepo,
            UserRefRepository userRefRepository,
            LoanRequiredDocRepository requiredDocRepo,
            JwtUtil jwtUtil) {
        this.loanRepo = loanRepo;
        this.docRepo = docRepo;
        this.userRefRepository = userRefRepository;
        this.requiredDocRepo = requiredDocRepo;
        this.jwtUtil = jwtUtil;
    }

    // ─────────────────────────────────────────────
    // GET /api/user/loans — list my applications
    // ─────────────────────────────────────────────
    @GetMapping
    @PreAuthorize("hasAnyRole('USER', 'ADMIN')")
    public ResponseEntity<List<LoanApplicationDto>> getMyApplications(
            @RequestHeader(value = "Authorization", required = false) String authHeader) {
        Long userId = getUserId(authHeader);
        List<LoanApplication> apps = loanRepo.findByUserIdOrderBySubmittedAtDesc(userId);
        return ResponseEntity.ok(apps.stream().map(a -> toDto(a, null)).toList());
    }

    // ─────────────────────────────────────────────
    // POST /api/user/loans — submit new application
    // ─────────────────────────────────────────────
    @PostMapping
    @PreAuthorize("hasAnyRole('USER', 'ADMIN')")
    public ResponseEntity<?> createApplication(
            @RequestHeader(value = "Authorization", required = false) String authHeader,
            @Valid @RequestBody LoanApplicationCreateRequest req) {

        if (!VALID_LOAN_TYPES.contains(req.loanType()))
            return ResponseEntity.badRequest().body(Map.of("message", "Invalid loan type: " + req.loanType()));
        if (!VALID_EMPLOYMENT_TYPES.contains(req.employmentType()))
            return ResponseEntity.badRequest()
                    .body(Map.of("message", "Invalid employment type: " + req.employmentType()));

        Long userId = getUserId(authHeader);
        LoanApplication app = new LoanApplication();
        app.setUserId(userId);
        app.setLoanType(req.loanType());
        app.setAmountRequested(req.amountRequested());
        app.setDurationMonths(req.durationMonths());
        app.setPurpose(req.purpose());
        app.setEmploymentType(req.employmentType());
        app.setMonthlyIncome(req.monthlyIncome());
        app.setVehicleFiscalPower(req.vehicleFiscalPower());
        app.setVehicleValue(req.vehicleValue());
        app.setPropertyValue(req.propertyValue());
        app.setStatus("DRAFT");
        app = loanRepo.save(app);
        return ResponseEntity.ok(toDto(app, null));
    }

    // ─────────────────────────────────────────────
    // GET /api/user/loans/{id}
    // ─────────────────────────────────────────────
    @GetMapping("/{id}")
    @PreAuthorize("hasAnyRole('USER', 'ADMIN')")
    public ResponseEntity<?> getApplication(
            @RequestHeader(value = "Authorization", required = false) String authHeader,
            @PathVariable Long id) {
        Long userId = getUserId(authHeader);
        LoanApplication app = loanRepo.findById(id).orElse(null);
        if (app == null)
            return ResponseEntity.notFound().build();
        if (!app.getUserId().equals(userId))
            return ResponseEntity.status(403).body(Map.of("message", "Access denied"));
        int docCount = docRepo.findByLoanApplication_IdOrderByUploadedAtDesc(id).size();
        return ResponseEntity.ok(toDto(app, docCount));
    }

    // ─────────────────────────────────────────────
    // GET /api/user/loans/{id}/documents
    // ─────────────────────────────────────────────
    @GetMapping("/{id}/documents")
    @PreAuthorize("hasAnyRole('USER', 'ADMIN')")
    public ResponseEntity<?> getDocuments(
            @RequestHeader(value = "Authorization", required = false) String authHeader,
            @PathVariable Long id) {
        Long userId = getUserId(authHeader);
        LoanApplication app = loanRepo.findById(id).orElse(null);
        if (app == null)
            return ResponseEntity.notFound().build();
        if (!app.getUserId().equals(userId))
            return ResponseEntity.status(403).body(Map.of("message", "Access denied"));
        List<LoanDocument> docs = docRepo.findByLoanApplication_IdOrderByUploadedAtDesc(id);
        return ResponseEntity.ok(docs.stream().map(this::toDocDto).toList());
    }

    // ─────────────────────────────────────────────
    // POST /api/user/loans/{id}/documents — upload
    // ─────────────────────────────────────────────
    @PostMapping(value = "/{id}/documents", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    @PreAuthorize("hasAnyRole('USER', 'ADMIN')")
    public ResponseEntity<?> uploadDocument(
            @RequestHeader(value = "Authorization", required = false) String authHeader,
            @PathVariable Long id,
            @RequestParam("docType") String docType,
            @RequestParam("file") MultipartFile file) throws IOException {

        Long userId = getUserId(authHeader);
        LoanApplication app = loanRepo.findById(id).orElse(null);
        if (app == null)
            return ResponseEntity.notFound().build();
        if (!app.getUserId().equals(userId))
            return ResponseEntity.status(403).body(Map.of("message", "Access denied"));
        if ("APPROVED".equals(app.getStatus()) || "REJECTED".equals(app.getStatus()))
            return ResponseEntity.badRequest().body(Map.of("message", "Cannot modify a finalized application"));
        if (file.isEmpty())
            return ResponseEntity.badRequest().body(Map.of("message", "File is empty"));
        if (file.getSize() > 10 * 1024 * 1024)
            return ResponseEntity.badRequest().body(Map.of("message", "File exceeds 10MB limit"));

        LoanDocument doc = new LoanDocument();
        doc.setLoanApplication(app);
        doc.setDocType(docType);
        doc.setFileName(file.getOriginalFilename());
        doc.setFileData(file.getBytes());
        doc.setContentType(file.getContentType());
        doc = docRepo.save(doc);
        return ResponseEntity.ok(toDocDto(doc));
    }

    // ─────────────────────────────────────────────
    // DELETE /api/user/loans/{id}/documents/{docId}
    // ─────────────────────────────────────────────
    @DeleteMapping("/{id}/documents/{docId}")
    @PreAuthorize("hasAnyRole('USER', 'ADMIN')")
    public ResponseEntity<?> deleteDocument(
            @RequestHeader(value = "Authorization", required = false) String authHeader,
            @PathVariable Long id,
            @PathVariable Long docId) {
        Long userId = getUserId(authHeader);
        LoanApplication app = loanRepo.findById(id).orElse(null);
        if (app == null)
            return ResponseEntity.notFound().build();
        if (!app.getUserId().equals(userId))
            return ResponseEntity.status(403).body(Map.of("message", "Access denied"));
        LoanDocument doc = docRepo.findById(docId).orElse(null);
        if (doc == null || !doc.getLoanApplication().getId().equals(id))
            return ResponseEntity.notFound().build();
        docRepo.delete(doc);
        return ResponseEntity.noContent().build();
    }

    // ─────────────────────────────────────────────
    // POST /api/user/loans/{id}/submit — submit draft
    // ─────────────────────────────────────────────
    @PostMapping("/{id}/submit")
    @PreAuthorize("hasAnyRole('USER', 'ADMIN')")
    public ResponseEntity<?> submitApplication(
            @RequestHeader(value = "Authorization", required = false) String authHeader,
            @PathVariable Long id) {
        Long userId = getUserId(authHeader);
        LoanApplication app = loanRepo.findById(id).orElse(null);
        if (app == null)
            return ResponseEntity.notFound().build();
        if (!app.getUserId().equals(userId))
            return ResponseEntity.status(403).body(Map.of("message", "Access denied"));
        app.setStatus("PENDING");
        loanRepo.save(app);
        return ResponseEntity.ok(toDto(app, null));
    }

    // ─────────────────────────────────────────────
    // DELETE /api/user/loans/{id} — cancel (soft)
    // ─────────────────────────────────────────────
    @DeleteMapping("/{id}")
    @PreAuthorize("hasAnyRole('USER', 'ADMIN')")
    public ResponseEntity<?> deleteApplication(
            @RequestHeader(value = "Authorization", required = false) String authHeader,
            @PathVariable Long id) {
        Long userId = getUserId(authHeader);
        LoanApplication app = loanRepo.findById(id).orElse(null);
        if (app == null)
            return ResponseEntity.notFound().build();
        if (!app.getUserId().equals(userId))
            return ResponseEntity.status(403).body(Map.of("message", "Access denied"));

        String currentStatus = app.getStatus();

        // DRAFT = user abandoned before submitting → hard delete (no trace left)
        if ("DRAFT".equals(currentStatus)) {
            docRepo.findByLoanApplication_IdOrderByUploadedAtDesc(id).forEach(docRepo::delete);
            loanRepo.delete(app);
            return ResponseEntity.noContent().build();
        }

        // Already finalized → cannot cancel
        if ("APPROVED".equals(currentStatus) || "REJECTED".equals(currentStatus)
                || "CANCELED_BY_CLIENT".equals(currentStatus)) {
            return ResponseEntity.badRequest()
                    .body(Map.of("message", "Cannot cancel a loan in status: " + currentStatus));
        }

        // Submitted but not yet finalized → soft cancel (keep record for audit)
        app.setStatus("CANCELED_BY_CLIENT");
        loanRepo.save(app);

        return ResponseEntity.ok(toDto(app, null));
    }

    // ─────────────────────────────────────────────
    // GET /api/user/loans/required-docs/{loanType}
    // Returns the full ordered list from the DB (system defaults + custom).
    // The DB is the single source of truth — no hardcoded logic here.
    // ─────────────────────────────────────────────
    @GetMapping("/required-docs/{loanType}")
    @PreAuthorize("hasAnyRole('USER', 'ADMIN')")
    public ResponseEntity<?> getRequiredDocs(@PathVariable String loanType) {
        if (!VALID_LOAN_TYPES.contains(loanType))
            return ResponseEntity.badRequest().body(Map.of("message", "Invalid loan type: " + loanType));

        return ResponseEntity.ok(
                requiredDocRepo.findByLoanTypeOrderByCreatedAtAsc(loanType)
                        .stream()
                        .map(d -> new LoanRequiredDocDto(d.getId(), d.getLoanType(), d.getDocName(),
                                d.getCreatedAt()))
                        .toList());
    }

    // ─── helpers ───────────────────────────────────

    private Long getUserId(String authHeader) {
        if (authHeader == null || !authHeader.startsWith("Bearer "))
            throw new IllegalStateException("No token");
        Claims claims = jwtUtil.parseToken(authHeader.substring(7));
        return Long.parseLong(claims.getSubject());
    }

    private LoanApplicationDto toDto(LoanApplication a, Integer docCount) {
        String userName = userRefRepository.findById(a.getUserId())
                .map(u -> u.getFullName()).orElse(null);
        int dc = docCount != null ? docCount : docRepo.findByLoanApplication_IdOrderByUploadedAtDesc(a.getId()).size();
        return new LoanApplicationDto(
                a.getId(), a.getUserId(), userName, a.getLoanType(),
                a.getAmountRequested(), a.getDurationMonths(), a.getPurpose(),
                a.getEmploymentType(), a.getMonthlyIncome(),
                a.getVehicleFiscalPower(), a.getVehicleValue(), a.getPropertyValue(),
                a.getStatus(), a.getAdminNotes(), a.getSubmittedAt(), a.getUpdatedAt(),
                dc, a.isChargeApproved(), a.isChefApproved());
    }

    private LoanDocumentDto toDocDto(LoanDocument d) {
        return new LoanDocumentDto(d.getId(), d.getLoanApplication().getId(),
                d.getDocType(), d.getFileName(), d.getContentType(), d.getUploadedAt());
    }
}
