package com.attijari.tijtransfers.controller;

import com.attijari.tijtransfers.dto.CreateTransactionHistoryRequestPayload;
import com.attijari.tijtransfers.dto.TransactionHistoryRequestDto;
import com.attijari.tijtransfers.entity.TransactionHistoryRequest;
import com.attijari.tijtransfers.repository.TransactionHistoryRequestRepository;
import com.attijari.tijtransfers.repository.AccountTransactionRepository;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.List;
import java.util.stream.Collectors;

@RestController
@RequestMapping("/api/user/transaction-history-requests")
@PreAuthorize("hasRole('USER')")
public class UserTransactionHistoryController {

    @Autowired
    private TransactionHistoryRequestRepository requestRepository;

    @Autowired
    private AccountTransactionRepository transactionRepository;

    @PostMapping
    public ResponseEntity<TransactionHistoryRequestDto> createRequest(
            @Valid @RequestBody CreateTransactionHistoryRequestPayload payload,
            HttpServletRequest req) {
        Long userId = (Long) req.getAttribute("jwtUserId");
        if (userId == null) return ResponseEntity.status(401).build();

        TransactionHistoryRequest r = new TransactionHistoryRequest();
        r.setUserId(userId);
        r.setStartDate(LocalDate.parse(payload.startDate()));
        r.setEndDate(LocalDate.parse(payload.endDate()));
        r.setStatus("PENDING_CHARGE");

        r = requestRepository.save(r);

        return ResponseEntity.created(java.net.URI.create("/api/user/transaction-history-requests/" + r.getId()))
                .body(toDto(r));
    }

    @GetMapping
    public ResponseEntity<List<TransactionHistoryRequestDto>> getMyRequests(HttpServletRequest req) {
        Long userId = (Long) req.getAttribute("jwtUserId");
        if (userId == null) return ResponseEntity.status(401).build();

        List<TransactionHistoryRequestDto> res = requestRepository.findByUserIdOrderByCreatedAtDesc(userId)
                .stream()
                .map(this::toDto)
                .collect(Collectors.toList());

        return ResponseEntity.ok(res);
    }

    @GetMapping("/{id}/transactions")
    public ResponseEntity<List<com.attijari.tijtransfers.dto.AccountTransactionDto>> getTransactionsForRequest(
            @PathVariable Long id, HttpServletRequest req) {
        Long userId = (Long) req.getAttribute("jwtUserId");
        if (userId == null) return ResponseEntity.status(401).build();

        TransactionHistoryRequest r = requestRepository.findById(id).orElse(null);
        if (r == null || !r.getUserId().equals(userId)) {
            return ResponseEntity.notFound().build();
        }

        if (!"APPROVED".equals(r.getStatus())) {
            return ResponseEntity.status(403).build(); // Not approved yet
        }

        LocalDateTime start = r.getStartDate().atStartOfDay();
        LocalDateTime end = r.getEndDate().plusDays(1).atStartOfDay();

        List<com.attijari.tijtransfers.dto.AccountTransactionDto> txs = transactionRepository
                .findByUserIdAndCreatedAtBetweenOrderByCreatedAtDesc(userId, start, end)
                .stream()
                .map(t -> new com.attijari.tijtransfers.dto.AccountTransactionDto(
                        t.getId(), t.getUserId(), null, t.getType(), t.getAmount(),
                        t.getCreatedAt() != null ? t.getCreatedAt().toString() : null
                ))
                .collect(Collectors.toList());

        return ResponseEntity.ok(txs);
    }

    private TransactionHistoryRequestDto toDto(TransactionHistoryRequest r) {
        return new TransactionHistoryRequestDto(
                r.getId(),
                r.getUserId(),
                null,
                r.getStartDate().toString(),
                r.getEndDate().toString(),
                r.getStatus(),
                r.getCreatedAt() != null ? r.getCreatedAt().toString() : null
        );
    }
}
