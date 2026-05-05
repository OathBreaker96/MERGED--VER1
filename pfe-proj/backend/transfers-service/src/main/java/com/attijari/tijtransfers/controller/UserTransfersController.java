package com.attijari.tijtransfers.controller;

import com.attijari.tijtransfers.dto.*;
import com.attijari.tijtransfers.entity.*;
import com.attijari.tijtransfers.repository.*;
import com.attijari.tijtransfers.security.JwtUtil;
import jakarta.validation.Valid;
import org.springframework.data.domain.PageRequest;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

import java.math.BigDecimal;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/user")
public class UserTransfersController {

    private static final int BENEFICIARY_SEARCH_MIN_LENGTH = 2;
    private static final int BENEFICIARY_SEARCH_LIMIT = 10;
    private static final String BENEFICIARY_ROLE = "USER";

    private final UserRefRepository userRefRepository;
    private final UserAccountRepository userAccountRepository;
    private final AccountTransactionRepository accountTransactionRepository;
    private final TransferRepository transferRepository;
    private final JwtUtil jwtUtil;

    public UserTransfersController(UserRefRepository userRefRepository,
                                   UserAccountRepository userAccountRepository,
                                   AccountTransactionRepository accountTransactionRepository,
                                   TransferRepository transferRepository,
                                   JwtUtil jwtUtil) {
        this.userRefRepository = userRefRepository;
        this.userAccountRepository = userAccountRepository;
        this.accountTransactionRepository = accountTransactionRepository;
        this.transferRepository = transferRepository;
        this.jwtUtil = jwtUtil;
    }

    @GetMapping("/beneficiaries/search")
    @PreAuthorize("hasAnyRole('USER', 'ADMIN')")
    public ResponseEntity<List<BeneficiarySearchResultDto>> searchBeneficiaries(
            @RequestParam(value = "q", required = false) String q,
            @RequestHeader(value = "Authorization", required = false) String authHeader) {
        Long currentUserId = getUserIdFromToken(authHeader);
        List<UserRef> users;
        if (q == null || q.trim().length() < BENEFICIARY_SEARCH_MIN_LENGTH) {
            users = userRefRepository.findRandomUsersByRoleExcluding(BENEFICIARY_ROLE, currentUserId);
        } else {
            users = userRefRepository
                    .findByAuthenticatorContainingIgnoreCaseAndRole(q.trim(), BENEFICIARY_ROLE, PageRequest.of(0, BENEFICIARY_SEARCH_LIMIT))
                    .getContent()
                    .stream()
                    .filter(u -> !u.getId().equals(currentUserId))
                    .toList();
        }
        List<BeneficiarySearchResultDto> dtos = users.stream()
                .filter(u -> u.getRole() != null && BENEFICIARY_ROLE.equalsIgnoreCase(u.getRole()))
                .map(u -> new BeneficiarySearchResultDto(u.getId(), u.getFullName(), u.getAuthenticator() != null ? u.getAuthenticator() : ""))
                .toList();
        return ResponseEntity.ok(dtos);
    }

    @PostMapping("/transfers")
    @PreAuthorize("hasAnyRole('USER', 'ADMIN')")
    @Transactional
    public ResponseEntity<?> createTransfer(
            @Valid @RequestBody CreateTransferRequest request,
            @RequestHeader(value = "Authorization", required = false) String authHeader) {
        Long fromUserId = getUserIdFromToken(authHeader);
        Long toUserId = request.recipientUserId();
        if (fromUserId.equals(toUserId)) {
            return ResponseEntity.badRequest().body(Map.of("message", "Cannot transfer to yourself"));
        }
        UserRef recipient = userRefRepository.findById(toUserId).orElse(null);
        if (recipient == null) {
            return ResponseEntity.badRequest().body(Map.of("message", "Recipient not found"));
        }
        if (recipient.getRole() == null || !BENEFICIARY_ROLE.equalsIgnoreCase(recipient.getRole())) {
            return ResponseEntity.badRequest().body(Map.of("message", "Transfers can only be made to user accounts"));
        }
        if (request.amount().compareTo(BigDecimal.ZERO) <= 0) {
            return ResponseEntity.badRequest().body(Map.of("message", "Amount must be positive"));
        }

        UserAccount senderAccount = userAccountRepository.findByUserId(fromUserId)
                .orElseGet(() -> {
                    UserAccount a = new UserAccount();
                    a.setUserId(fromUserId);
                    a.setBalance(BigDecimal.ZERO);
                    return userAccountRepository.save(a);
                });
        if (senderAccount.getBalance().compareTo(request.amount()) < 0) {
            return ResponseEntity.status(HttpStatus.BAD_REQUEST).body(Map.of("message", "Insufficient balance"));
        }

        UserAccount receiverAccount = userAccountRepository.findByUserId(toUserId)
                .orElseGet(() -> {
                    UserAccount a = new UserAccount();
                    a.setUserId(toUserId);
                    a.setBalance(BigDecimal.ZERO);
                    return userAccountRepository.save(a);
                });

        senderAccount.setBalance(senderAccount.getBalance().subtract(request.amount()));
        receiverAccount.setBalance(receiverAccount.getBalance().add(request.amount()));
        userAccountRepository.save(senderAccount);
        userAccountRepository.save(receiverAccount);

        AccountTransaction withdrawTx = new AccountTransaction();
        withdrawTx.setUserId(fromUserId);
        withdrawTx.setAmount(request.amount());
        withdrawTx.setType("WITHDRAW");
        accountTransactionRepository.save(withdrawTx);

        AccountTransaction depositTx = new AccountTransaction();
        depositTx.setUserId(toUserId);
        depositTx.setAmount(request.amount());
        depositTx.setType("DEPOSIT");
        accountTransactionRepository.save(depositTx);

        Transfer transfer = new Transfer();
        transfer.setFromUserId(fromUserId);
        transfer.setToUserId(toUserId);
        transfer.setAmount(request.amount());
        transfer.setReference(request.reference());
        transferRepository.save(transfer);

        String createdAtStr = transfer.getCreatedAt() != null ? transfer.getCreatedAt().toString() : null;
        return ResponseEntity.status(HttpStatus.CREATED).body(new TransferDto(
                transfer.getId(), transfer.getToUserId(), recipient.getFullName(),
                transfer.getAmount(), transfer.getReference(), createdAtStr));
    }

    @PostMapping("/transfers/by-authenticator")
    @PreAuthorize("hasAnyRole('USER', 'ADMIN')")
    @Transactional
    public ResponseEntity<?> createTransferByAuthenticator(
            @Valid @RequestBody CreateTransferByAuthenticatorRequest request,
            @RequestHeader(value = "Authorization", required = false) String authHeader) {
        Long fromUserId = getUserIdFromToken(authHeader);
        UserRef recipient = userRefRepository.findByAuthenticator(request.recipientAuthenticator().trim()).orElse(null);
        if (recipient == null) {
            return ResponseEntity.badRequest()
                    .body(Map.of("message", "Recipient not found with authenticator: " + request.recipientAuthenticator()));
        }
        Long toUserId = recipient.getId();
        if (fromUserId.equals(toUserId)) {
            return ResponseEntity.badRequest().body(Map.of("message", "Cannot transfer to yourself"));
        }
        if (recipient.getRole() == null || !BENEFICIARY_ROLE.equalsIgnoreCase(recipient.getRole())) {
            return ResponseEntity.badRequest().body(Map.of("message", "Transfers can only be made to user accounts"));
        }
        if (request.amount().compareTo(BigDecimal.ZERO) <= 0) {
            return ResponseEntity.badRequest().body(Map.of("message", "Amount must be positive"));
        }

        UserAccount senderAccount = userAccountRepository.findByUserId(fromUserId)
                .orElseGet(() -> {
                    UserAccount a = new UserAccount();
                    a.setUserId(fromUserId);
                    a.setBalance(BigDecimal.ZERO);
                    return userAccountRepository.save(a);
                });
        if (senderAccount.getBalance().compareTo(request.amount()) < 0) {
            return ResponseEntity.status(HttpStatus.BAD_REQUEST)
                    .body(Map.of("message", "Insufficient balance. Current balance: " + senderAccount.getBalance() + " TND"));
        }

        UserAccount receiverAccount = userAccountRepository.findByUserId(toUserId)
                .orElseGet(() -> {
                    UserAccount a = new UserAccount();
                    a.setUserId(toUserId);
                    a.setBalance(BigDecimal.ZERO);
                    return userAccountRepository.save(a);
                });

        senderAccount.setBalance(senderAccount.getBalance().subtract(request.amount()));
        receiverAccount.setBalance(receiverAccount.getBalance().add(request.amount()));
        userAccountRepository.save(senderAccount);
        userAccountRepository.save(receiverAccount);

        AccountTransaction withdrawTx = new AccountTransaction();
        withdrawTx.setUserId(fromUserId);
        withdrawTx.setAmount(request.amount());
        withdrawTx.setType("WITHDRAW");
        accountTransactionRepository.save(withdrawTx);

        AccountTransaction depositTx = new AccountTransaction();
        depositTx.setUserId(toUserId);
        depositTx.setAmount(request.amount());
        depositTx.setType("DEPOSIT");
        accountTransactionRepository.save(depositTx);

        Transfer transfer = new Transfer();
        transfer.setFromUserId(fromUserId);
        transfer.setToUserId(toUserId);
        transfer.setAmount(request.amount());
        transfer.setReference(request.reference());
        transferRepository.save(transfer);

        String createdAtStr = transfer.getCreatedAt() != null ? transfer.getCreatedAt().toString() : null;
        return ResponseEntity.status(HttpStatus.CREATED).body(new TransferDto(
                transfer.getId(), transfer.getToUserId(), recipient.getFullName(),
                transfer.getAmount(), transfer.getReference(), createdAtStr));
    }

    @GetMapping("/transfers")
    @PreAuthorize("hasAnyRole('USER', 'ADMIN')")
    public ResponseEntity<List<TransferDto>> getMyTransfers(
            @RequestHeader(value = "Authorization", required = false) String authHeader) {
        Long userId = getUserIdFromToken(authHeader);
        List<Transfer> list = transferRepository.findByFromUserIdOrderByCreatedAtDesc(userId);
        List<TransferDto> dtos = list.stream()
                .map(t -> {
                    UserRef toUser = userRefRepository.findById(t.getToUserId()).orElse(null);
                    String toUserName = toUser != null ? toUser.getFullName() : "User #" + t.getToUserId();
                    String createdAtStr = t.getCreatedAt() != null ? t.getCreatedAt().toString() : null;
                    return new TransferDto(t.getId(), t.getToUserId(), toUserName, t.getAmount(), t.getReference(), createdAtStr);
                })
                .toList();
        return ResponseEntity.ok(dtos);
    }

    private Long getUserIdFromToken(String authHeader) {
        if (authHeader == null || !authHeader.startsWith("Bearer ")) throw new IllegalStateException("No token");
        String token = authHeader.substring(7);
        return Long.parseLong(jwtUtil.parseToken(token).getSubject());
    }
}
