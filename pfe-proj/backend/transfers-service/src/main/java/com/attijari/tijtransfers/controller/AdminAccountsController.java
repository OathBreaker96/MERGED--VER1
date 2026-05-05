package com.attijari.tijtransfers.controller;

import com.attijari.tijtransfers.dto.AmountRequest;
import com.attijari.tijtransfers.dto.UserAccountDto;
import com.attijari.tijtransfers.entity.AccountTransaction;
import com.attijari.tijtransfers.entity.UserAccount;
import com.attijari.tijtransfers.entity.UserRef;
import com.attijari.tijtransfers.repository.AccountTransactionRepository;
import com.attijari.tijtransfers.repository.UserAccountRepository;
import com.attijari.tijtransfers.repository.UserRefRepository;
import com.attijari.tijtransfers.service.AuditService;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.validation.Valid;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.core.userdetails.UserDetails;
import org.springframework.web.bind.annotation.*;

import java.math.BigDecimal;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

@RestController
@RequestMapping("/api/admin")
public class AdminAccountsController {

    private final UserAccountRepository userAccountRepository;
    private final UserRefRepository userRefRepository;
    private final AccountTransactionRepository accountTransactionRepository;
    private final AuditService auditService;

    public AdminAccountsController(UserAccountRepository userAccountRepository,
                                   UserRefRepository userRefRepository,
                                   AccountTransactionRepository accountTransactionRepository,
                                   AuditService auditService) {
        this.userAccountRepository = userAccountRepository;
        this.userRefRepository = userRefRepository;
        this.accountTransactionRepository = accountTransactionRepository;
        this.auditService = auditService;
    }

    @GetMapping("/accounts")
    @PreAuthorize("hasAnyRole('SUPER_ADMIN', 'FRONT_OFFICE')")
    public ResponseEntity<List<UserAccountDto>> listAccounts(
            @AuthenticationPrincipal UserDetails userDetails,
            HttpServletRequest request) {
        String admin = userDetails != null ? userDetails.getUsername() : "unknown";
        Long agencyId = (Long) request.getAttribute("jwtAgencyId");

        List<UserRef> users = userRefRepository.findAll().stream()
                .filter(u -> "USER".equals(u.getRole()))
                .collect(Collectors.toList());

        // Filter by agency for non-SUPER_ADMIN
        if (agencyId != null) {
            users = users.stream()
                    .filter(u -> agencyId.equals(u.getMasterAgencyId()))
                    .collect(Collectors.toList());
        }

        Map<Long, UserAccount> accountsByUser = userAccountRepository.findAll().stream()
                .collect(Collectors.toMap(UserAccount::getUserId, a -> a));
        List<UserAccountDto> dtos = users.stream()
                .map(u -> {
                    UserAccount a = accountsByUser.get(u.getId());
                    BigDecimal balance = a != null ? a.getBalance() : BigDecimal.ZERO;
                    return new UserAccountDto(u.getId(), u.getFullName(), balance);
                })
                .toList();
        auditService.log(admin, "ACCOUNT_LIST_VIEWED", "account", null, null);
        return ResponseEntity.ok(dtos);
    }

    @PostMapping("/accounts/{userId}/deposit")
    @PreAuthorize("hasAnyRole('SUPER_ADMIN', 'FRONT_OFFICE')")
    public ResponseEntity<?> deposit(@PathVariable Long userId,
                                     @Valid @RequestBody AmountRequest request,
                                     @AuthenticationPrincipal UserDetails userDetails,
                                     HttpServletRequest httpRequest) {
        String admin = userDetails != null ? userDetails.getUsername() : "unknown";
        Long agencyId = (Long) httpRequest.getAttribute("jwtAgencyId");

        UserRef targetUser = userRefRepository.findById(userId).orElse(null);
        if (targetUser == null) {
            return ResponseEntity.badRequest().body(Map.of("message", "User not found"));
        }
        if (agencyId != null && !agencyId.equals(targetUser.getMasterAgencyId())) {
            return ResponseEntity.status(403).body(Map.of("message", "Access denied: user belongs to a different agency"));
        }

        UserAccount account = userAccountRepository.findByUserId(userId)
                .orElseGet(() -> {
                    UserAccount a = new UserAccount();
                    a.setUserId(userId);
                    a.setBalance(BigDecimal.ZERO);
                    return a;
                });
        account.setBalance(account.getBalance().add(request.amount()));
        userAccountRepository.save(account);
        AccountTransaction tx = new AccountTransaction();
        tx.setUserId(userId);
        tx.setAmount(request.amount());
        tx.setType("DEPOSIT");
        accountTransactionRepository.save(tx);
        auditService.log(admin, "ACCOUNT_DEPOSIT", "account", userId, "amount=" + request.amount());
        return ResponseEntity.ok(toDto(account, targetUser));
    }

    @PostMapping("/accounts/{userId}/withdraw")
    @PreAuthorize("hasAnyRole('SUPER_ADMIN', 'FRONT_OFFICE')")
    public ResponseEntity<?> withdraw(@PathVariable Long userId,
                                      @Valid @RequestBody AmountRequest request,
                                      @AuthenticationPrincipal UserDetails userDetails,
                                      HttpServletRequest httpRequest) {
        String admin = userDetails != null ? userDetails.getUsername() : "unknown";
        Long agencyId = (Long) httpRequest.getAttribute("jwtAgencyId");

        UserRef targetUser = userRefRepository.findById(userId).orElse(null);
        if (targetUser == null) {
            return ResponseEntity.badRequest().body(Map.of("message", "User not found"));
        }
        if (agencyId != null && !agencyId.equals(targetUser.getMasterAgencyId())) {
            return ResponseEntity.status(403).body(Map.of("message", "Access denied: user belongs to a different agency"));
        }

        UserAccount account = userAccountRepository.findByUserId(userId).orElse(null);
        if (account == null || account.getBalance().compareTo(request.amount()) < 0) {
            return ResponseEntity.badRequest().body(Map.of("message", "Insufficient balance"));
        }
        account.setBalance(account.getBalance().subtract(request.amount()));
        userAccountRepository.save(account);
        AccountTransaction tx = new AccountTransaction();
        tx.setUserId(userId);
        tx.setAmount(request.amount());
        tx.setType("WITHDRAW");
        accountTransactionRepository.save(tx);
        auditService.log(admin, "ACCOUNT_WITHDRAW", "account", userId, "amount=" + request.amount());
        return ResponseEntity.ok(toDto(account, targetUser));
    }

    private UserAccountDto toDto(UserAccount a, UserRef user) {
        String userName = user != null ? user.getFullName() : "User #" + a.getUserId();
        return new UserAccountDto(a.getUserId(), userName, a.getBalance());
    }
}
