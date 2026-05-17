package com.attijari.tijloans.controller;

import com.attijari.tijloans.entity.LoanType;
import com.attijari.tijloans.repository.LoanTypeRepository;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

@RestController
@RequestMapping("/api/loans/public")
public class PublicLoanConfigController {

    private final LoanTypeRepository loanTypeRepository;

    public PublicLoanConfigController(LoanTypeRepository loanTypeRepository) {
        this.loanTypeRepository = loanTypeRepository;
    }

    @GetMapping("/types")
    public ResponseEntity<List<LoanType>> getActiveLoanTypes() {
        return ResponseEntity.ok(loanTypeRepository.findByActiveTrue());
    }

    @GetMapping("/types/{code}")
    public ResponseEntity<LoanType> getLoanType(@PathVariable String code) {
        return loanTypeRepository.findByCode(code)
                .map(ResponseEntity::ok)
                .orElse(ResponseEntity.notFound().build());
    }
}
