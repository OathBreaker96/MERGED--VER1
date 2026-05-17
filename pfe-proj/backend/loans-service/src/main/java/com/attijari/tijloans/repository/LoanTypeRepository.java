package com.attijari.tijloans.repository;

import com.attijari.tijloans.entity.LoanType;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;

public interface LoanTypeRepository extends JpaRepository<LoanType, Long> {
    Optional<LoanType> findByCode(String code);
    List<LoanType> findByActiveTrue();
}
