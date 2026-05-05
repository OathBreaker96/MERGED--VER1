package com.attijari.tijloans.repository;

import com.attijari.tijloans.entity.LoanRequiredDoc;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface LoanRequiredDocRepository extends JpaRepository<LoanRequiredDoc, Long> {
    /** Returns all docs for a loan type sorted by created_at ascending (legacy). */
    List<LoanRequiredDoc> findByLoanTypeOrderByCreatedAt(String loanType);

    /** Returns system docs first, then custom docs, both ordered by created_at. */
    List<LoanRequiredDoc> findByLoanTypeOrderByIsSystemDescCreatedAtAsc(String loanType);

    boolean existsByLoanTypeAndDocName(String loanType, String docName);
}
