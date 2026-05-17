package com.attijari.tijloans.repository;

import com.attijari.tijloans.entity.LoanDocument;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface LoanDocumentRepository extends JpaRepository<LoanDocument, Long> {
    List<LoanDocument> findByLoanApplication_IdOrderByUploadedAtDesc(Long loanApplicationId);
    void deleteByLoanApplication_Id(Long loanApplicationId);
}
