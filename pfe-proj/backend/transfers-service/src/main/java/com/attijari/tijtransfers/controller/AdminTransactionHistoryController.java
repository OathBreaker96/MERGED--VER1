package com.attijari.tijtransfers.controller;

import com.attijari.tijtransfers.dto.TransactionHistoryRequestDto;
import com.attijari.tijtransfers.entity.TransactionHistoryRequest;
import com.attijari.tijtransfers.entity.UserRef;
import com.attijari.tijtransfers.repository.TransactionHistoryRequestRepository;
import com.attijari.tijtransfers.repository.UserRefRepository;
import com.attijari.tijtransfers.service.AuditService;
import jakarta.servlet.http.HttpServletRequest;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

@RestController
@RequestMapping("/api/admin/transaction-history-requests")
@PreAuthorize("hasAnyRole('SUPER_ADMIN', 'CHEF_AGENCE', 'CHARGE')")
public class AdminTransactionHistoryController {

    @Autowired
    private TransactionHistoryRequestRepository requestRepository;

    @Autowired
    private UserRefRepository userRefRepository;

    @Autowired
    private AuditService auditService;

    @GetMapping
    public ResponseEntity<List<TransactionHistoryRequestDto>> getAllRequests(HttpServletRequest req) {
        Long agencyId = (Long) req.getAttribute("jwtAgencyId");
        
        List<TransactionHistoryRequest> requests = requestRepository.findAll();
        
        // Filter by agency if not super admin
        if (agencyId != null) {
            requests = requests.stream().filter(r -> {
                UserRef u = userRefRepository.findById(r.getUserId()).orElse(null);
                return u != null && u.getMasterAgencyId() != null && agencyId.equals(u.getMasterAgencyId());
            }).collect(Collectors.toList());
        }

        List<TransactionHistoryRequestDto> res = requests.stream()
                .map(this::toDto)
                .collect(Collectors.toList());
        
        return ResponseEntity.ok(res);
    }

    @PatchMapping("/{id}/status")
    public ResponseEntity<TransactionHistoryRequestDto> updateStatus(
            @PathVariable Long id,
            @RequestBody Map<String, String> payload,
            HttpServletRequest req) {
        String admin = (String) req.getAttribute("jwtSubject");
        String status = payload.get("status");
        if (status == null) return ResponseEntity.badRequest().build();

        TransactionHistoryRequest r = requestRepository.findById(id).orElse(null);
        if (r == null) return ResponseEntity.notFound().build();

        // Optional agency check can go here...
        
        r.setStatus(status);
        r = requestRepository.save(r);

        auditService.log(admin, "TX_HISTORY_REQUEST_UPDATED", "transaction_history_requests", r.getId(), "Status: " + status);

        return ResponseEntity.ok(toDto(r));
    }

    private TransactionHistoryRequestDto toDto(TransactionHistoryRequest r) {
        UserRef u = userRefRepository.findById(r.getUserId()).orElse(null);
        String name = u != null ? u.getFullName() : "User #" + r.getUserId();
        return new TransactionHistoryRequestDto(
                r.getId(),
                r.getUserId(),
                name,
                r.getStartDate().toString(),
                r.getEndDate().toString(),
                r.getStatus(),
                r.getCreatedAt() != null ? r.getCreatedAt().toString() : null
        );
    }
}
