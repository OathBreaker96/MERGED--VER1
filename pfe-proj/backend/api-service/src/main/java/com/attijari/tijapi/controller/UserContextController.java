package com.attijari.tijapi.controller;

import com.attijari.tijapi.dto.*;
import com.attijari.tijapi.entity.*;
import com.attijari.tijapi.repository.*;
import com.attijari.tijapi.security.JwtUtil;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.math.BigDecimal;
import java.time.format.DateTimeFormatter;
import java.util.List;

@RestController
@RequestMapping("/api/user")
public class UserContextController {

    private static final DateTimeFormatter TIME_FORMAT = DateTimeFormatter.ofPattern("HH:mm");
    private static final int LAST_TRANSACTIONS_LIMIT = 5;

    private final UserRefRepository userRefRepository;
    private final UserAccountRepository userAccountRepository;
    private final CardRepository cardRepository;
    private final SavingPlanRepository savingPlanRepository;
    private final AccountTransactionRepository accountTransactionRepository;
    private final AppointmentRepository appointmentRepository;
    private final JwtUtil jwtUtil;

    public UserContextController(UserRefRepository userRefRepository,
                                UserAccountRepository userAccountRepository,
                                CardRepository cardRepository,
                                SavingPlanRepository savingPlanRepository,
                                AccountTransactionRepository accountTransactionRepository,
                                AppointmentRepository appointmentRepository,
                                JwtUtil jwtUtil) {
        this.userRefRepository = userRefRepository;
        this.userAccountRepository = userAccountRepository;
        this.cardRepository = cardRepository;
        this.savingPlanRepository = savingPlanRepository;
        this.accountTransactionRepository = accountTransactionRepository;
        this.appointmentRepository = appointmentRepository;
        this.jwtUtil = jwtUtil;
    }

    @GetMapping("/context")
    @PreAuthorize("hasAnyRole('USER', 'ADMIN')")
    public ResponseEntity<UserContextDto> getContext(
            @RequestHeader(value = "Authorization", required = false) String authHeader) {
        Long userId = getUserIdFromToken(authHeader);

        UserRef userRef = userRefRepository.findByIdWithMasterAgency(userId).orElse(null);
        String agencyName = userRef != null && userRef.getMasterAgency() != null
                ? userRef.getMasterAgency().getName()
                : null;
        UserContextUserDto userDto = userRef != null
                ? new UserContextUserDto(
                userRef.getId(),
                userRef.getFullName(),
                userRef.getAuthenticator(),
                userRef.getRole(),
                userRef.getEmail(),
                userRef.getPhone(),
                agencyName)
                : new UserContextUserDto(userId, "User #" + userId, null, null, null, null, null);

        BigDecimal balance = userAccountRepository.findByUserId(userId)
                .map(UserAccount::getBalance)
                .orElse(BigDecimal.ZERO);
        UserAccountSummaryDto accountDto = new UserAccountSummaryDto(balance);

        List<Card> cards = cardRepository.findByUserIdOrderByIdDesc(userId);
        List<CardDto> cardDtos = cards.stream()
                .map(c -> toCardDto(c, userRef, balance))
                .toList();

        List<SavingPlan> plans = savingPlanRepository.findByUserIdOrderByIdDesc(userId);
        String userName = userRef != null ? userRef.getFullName() : "User #" + userId;
        List<SavingPlanDto> planDtos = plans.stream()
                .map(p -> toSavingPlanDto(p, userName))
                .toList();

        List<AccountTransaction> allTx = accountTransactionRepository.findByUserIdOrderByCreatedAtDesc(userId);
        List<AccountTransactionDto> lastTxDtos = allTx.stream()
                .limit(LAST_TRANSACTIONS_LIMIT)
                .map(tx -> new AccountTransactionDto(
                        tx.getId(),
                        tx.getUserId(),
                        userName,
                        tx.getType(),
                        tx.getAmount(),
                        tx.getCreatedAt() != null ? tx.getCreatedAt().toString() : null))
                .toList();

        List<Appointment> appointments = appointmentRepository.findByUserIdOrderByDateDescTimeDesc(userId);
        List<AppointmentDto> appointmentDtos = appointments.stream()
                .map(this::toAppointmentDto)
                .toList();

        UserContextDto context = new UserContextDto(
                userDto,
                accountDto,
                cardDtos,
                planDtos,
                lastTxDtos,
                appointmentDtos
        );
        return ResponseEntity.ok(context);
    }

    private Long getUserIdFromToken(String authHeader) {
        if (authHeader == null || !authHeader.startsWith("Bearer ")) {
            throw new IllegalStateException("No token");
        }
        String token = authHeader.substring(7);
        String subject = jwtUtil.parseToken(token).getSubject();
        return Long.parseLong(subject);
    }

    private CardDto toCardDto(Card c, UserRef user, BigDecimal balanceFromAccount) {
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

    private SavingPlanDto toSavingPlanDto(SavingPlan p, String userName) {
        String debitTimeStr = p.getDebitTime() != null ? p.getDebitTime().format(TIME_FORMAT) : null;
        return new SavingPlanDto(
                p.getId(),
                p.getUserId(),
                userName,
                p.getName(),
                p.getMonthlySaving(),
                p.getCurrentAmount(),
                p.getTargetAmount(),
                p.getPeriodType(),
                p.getPeriodInterval(),
                p.getAmountPerPeriod(),
                p.getCurrency(),
                p.getAutoDebitEnabled(),
                debitTimeStr,
                p.getDebitDayOfWeek(),
                p.getDebitDayOfMonth(),
                p.getNextDebitAt(),
                null
        );
    }

    private AppointmentDto toAppointmentDto(Appointment a) {
        String timeStr = a.getTime().getHour() < 12
                ? String.format("%02d:%02d AM", a.getTime().getHour() == 0 ? 12 : a.getTime().getHour(), a.getTime().getMinute())
                : String.format("%02d:%02d PM", a.getTime().getHour() == 12 ? 12 : a.getTime().getHour() - 12, a.getTime().getMinute());
        return new AppointmentDto(
                a.getId(),
                a.getUserId(),
                null,
                a.getService().getName(),
                a.getBranch().getName(),
                a.getDate().toString(),
                timeStr,
                a.getStatus()
        );
    }
}
