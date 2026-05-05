package com.attijari.tijapi.controller;

import com.attijari.tijapi.dto.UserAccountSummaryDto;
import com.attijari.tijapi.entity.UserAccount;
import com.attijari.tijapi.repository.UserAccountRepository;
import com.attijari.tijapi.security.JwtUtil;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.math.BigDecimal;

@RestController
@RequestMapping("/api/user")
public class UserAccountController {

    private final UserAccountRepository userAccountRepository;
    private final JwtUtil jwtUtil;

    public UserAccountController(UserAccountRepository userAccountRepository, JwtUtil jwtUtil) {
        this.userAccountRepository = userAccountRepository;
        this.jwtUtil = jwtUtil;
    }

    @GetMapping("/account")
    @PreAuthorize("hasAnyRole('USER', 'ADMIN')")
    public ResponseEntity<UserAccountSummaryDto> getMyAccount(
            @RequestHeader(value = "Authorization", required = false) String authHeader) {
        Long userId = getUserIdFromToken(authHeader);
        UserAccount account = userAccountRepository.findByUserId(userId)
                .orElseGet(() -> {
                    UserAccount a = new UserAccount();
                    a.setUserId(userId);
                    a.setBalance(BigDecimal.ZERO);
                    return userAccountRepository.save(a);
                });
        return ResponseEntity.ok(new UserAccountSummaryDto(account.getBalance()));
    }

    private Long getUserIdFromToken(String authHeader) {
        if (authHeader == null || !authHeader.startsWith("Bearer ")) {
            throw new IllegalStateException("No token");
        }
        String token = authHeader.substring(7);
        String subject = jwtUtil.parseToken(token).getSubject();
        return Long.parseLong(subject);
    }
}
