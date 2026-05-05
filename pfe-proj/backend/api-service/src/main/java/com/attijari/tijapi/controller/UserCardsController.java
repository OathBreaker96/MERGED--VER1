package com.attijari.tijapi.controller;

import com.attijari.tijapi.dto.CardDto;
import com.attijari.tijapi.entity.Card;
import com.attijari.tijapi.entity.UserAccount;
import com.attijari.tijapi.entity.UserRef;
import com.attijari.tijapi.repository.CardRepository;
import com.attijari.tijapi.repository.UserAccountRepository;
import com.attijari.tijapi.repository.UserRefRepository;
import com.attijari.tijapi.security.JwtUtil;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.math.BigDecimal;
import java.util.List;

@RestController
@RequestMapping("/api/user")
public class UserCardsController {

    private final CardRepository cardRepository;
    private final UserAccountRepository userAccountRepository;
    private final UserRefRepository userRefRepository;
    private final JwtUtil jwtUtil;

    public UserCardsController(CardRepository cardRepository,
                               UserAccountRepository userAccountRepository,
                               UserRefRepository userRefRepository,
                               JwtUtil jwtUtil) {
        this.cardRepository = cardRepository;
        this.userAccountRepository = userAccountRepository;
        this.userRefRepository = userRefRepository;
        this.jwtUtil = jwtUtil;
    }

    @GetMapping("/cards")
    @PreAuthorize("hasAnyRole('USER', 'ADMIN')")
    public ResponseEntity<List<CardDto>> getMyCards(
            @RequestHeader(value = "Authorization", required = false) String authHeader) {
        Long userId = getUserIdFromToken(authHeader);
        List<Card> cards = cardRepository.findByUserIdOrderByIdDesc(userId);
        BigDecimal balance = userAccountRepository.findByUserId(userId)
                .map(UserAccount::getBalance)
                .orElse(BigDecimal.ZERO);
        UserRef user = userRefRepository.findById(userId).orElse(null);
        List<CardDto> dtos = cards.stream()
                .map(c -> toDto(c, user, balance))
                .toList();
        return ResponseEntity.ok(dtos);
    }

    private Long getUserIdFromToken(String authHeader) {
        if (authHeader == null || !authHeader.startsWith("Bearer ")) {
            throw new IllegalStateException("No token");
        }
        String token = authHeader.substring(7);
        String subject = jwtUtil.parseToken(token).getSubject();
        return Long.parseLong(subject);
    }

    private CardDto toDto(Card c, UserRef user, BigDecimal balanceFromAccount) {
        String userName = user != null ? user.getFullName() : "User #" + c.getUserId();
        BigDecimal balance = balanceFromAccount != null ? balanceFromAccount : c.getBalanceOrLimit();
        return new CardDto(
                c.getId(),
                c.getUserId(),
                userName,
                c.getType(),
                c.getLast4(),
                c.getExpiry(),
                c.getStatus(),
                balance != null ? balance : BigDecimal.ZERO
        );
    }
}
