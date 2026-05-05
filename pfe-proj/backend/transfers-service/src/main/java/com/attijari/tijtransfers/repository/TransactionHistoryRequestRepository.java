package com.attijari.tijtransfers.repository;

import com.attijari.tijtransfers.entity.TransactionHistoryRequest;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;

public interface TransactionHistoryRequestRepository extends JpaRepository<TransactionHistoryRequest, Long> {
    List<TransactionHistoryRequest> findByUserIdOrderByCreatedAtDesc(Long userId);
}
