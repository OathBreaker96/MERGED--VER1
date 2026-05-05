package com.attijari.tijappointments.controller;

import com.attijari.tijappointments.dto.AppointmentDto;
import com.attijari.tijappointments.dto.AppointmentStatusRequest;
import com.attijari.tijappointments.entity.Appointment;
import com.attijari.tijappointments.entity.UserRef;
import com.attijari.tijappointments.repository.AppointmentRepository;
import com.attijari.tijappointments.repository.UserRefRepository;
import com.attijari.tijappointments.service.AuditService;
import jakarta.validation.Valid;
import org.springframework.data.domain.Sort;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.core.userdetails.UserDetails;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

@RestController
@RequestMapping("/api/admin")
public class AdminAppointmentsController {

    private final AppointmentRepository appointmentRepository;
    private final UserRefRepository userRefRepository;
    private final AuditService auditService;

    public AdminAppointmentsController(AppointmentRepository appointmentRepository,
                                       UserRefRepository userRefRepository,
                                       AuditService auditService) {
        this.appointmentRepository = appointmentRepository;
        this.userRefRepository = userRefRepository;
        this.auditService = auditService;
    }

    @GetMapping("/appointments")
    @PreAuthorize("hasAnyRole('SUPER_ADMIN', 'CHEF_AGENCE', 'CHARGE', 'FRONT_OFFICE')")
    public ResponseEntity<List<AppointmentDto>> listAppointments(
            @AuthenticationPrincipal UserDetails userDetails,
            jakarta.servlet.http.HttpServletRequest request) {
        String admin = userDetails != null ? userDetails.getUsername() : "unknown";
        Long agencyId = (Long) request.getAttribute("jwtAgencyId");

        List<Appointment> appointments = appointmentRepository.findAll(
                Sort.by(Sort.Order.desc("createdAt").with(Sort.NullHandling.NULLS_LAST)));
        Map<Long, UserRef> users = userRefRepository.findAll().stream()
                .collect(Collectors.toMap(UserRef::getId, u -> u));

        // Filter by agency if the admin is not SUPER_ADMIN
        if (agencyId != null) {
            appointments = appointments.stream().filter(a -> {
                UserRef u = users.get(a.getUserId());
                return u != null && u.getMasterAgency() != null && agencyId.equals(u.getMasterAgency().getId());
            }).toList();
        }

        List<AppointmentDto> dtos = appointments.stream()
                .map(a -> toDto(a, users.get(a.getUserId())))
                .toList();
        auditService.log(admin, "APPOINTMENT_LIST_VIEWED", "appointment", null, null);
        return ResponseEntity.ok(dtos);
    }

    @PostMapping("/appointments")
    @PreAuthorize("hasAnyRole('SUPER_ADMIN', 'CHEF_AGENCE', 'CHARGE')")
    public ResponseEntity<AppointmentDto> createAppointment(
            @Valid @RequestBody com.attijari.tijappointments.dto.AdminAppointmentCreateRequest request,
            @AuthenticationPrincipal UserDetails userDetails,
            jakarta.servlet.http.HttpServletRequest req) {
        String admin = userDetails != null ? userDetails.getUsername() : "unknown";
        Long agencyId = (Long) req.getAttribute("jwtAgencyId");

        // Verify user exists and belongs to admin's agency if not SUPER_ADMIN
        UserRef user = userRefRepository.findById(request.userId())
                .orElseThrow(() -> new IllegalArgumentException("User not found"));

        if (agencyId != null && (user.getMasterAgency() == null || !agencyId.equals(user.getMasterAgency().getId()))) {
            return ResponseEntity.status(403).build();
        }

        // Auto-select branch based on user's master agency if branchId is not provided
        com.attijari.tijappointments.entity.Branch branch = null;
        com.attijari.tijappointments.repository.BranchRepository branchRepo = 
                com.attijari.tijappointments.repository.BranchRepository.class.cast(
                    org.springframework.web.context.support.WebApplicationContextUtils
                    .getRequiredWebApplicationContext(req.getServletContext())
                    .getBean(com.attijari.tijappointments.repository.BranchRepository.class)
                );
        
        if (request.branchId() != null && request.branchId() != 0) {
            branch = branchRepo.findById(request.branchId())
                    .orElseThrow(() -> new IllegalArgumentException("Branch not found"));
        } else if (user.getMasterAgency() != null) {
            // Find branch by matching the agency code
            String code = user.getMasterAgency().getCode();
            branch = branchRepo.findAll().stream()
                    .filter(b -> b.getCode().equals(code))
                    .findFirst()
                    .orElseGet(() -> {
                        // Fallback: just use any branch if we can't match it (or throw)
                        return branchRepo.findAll().stream().findFirst().orElseThrow(() -> new IllegalArgumentException("No branches available"));
                    });
        } else {
            // Ultimate fallback
            branch = branchRepo.findAll().stream().findFirst().orElseThrow(() -> new IllegalArgumentException("No branches available"));
        }

        // Auto-select service if not provided
        com.attijari.tijappointments.entity.Service service = null;
        com.attijari.tijappointments.repository.ServiceRepository serviceRepo = 
                com.attijari.tijappointments.repository.ServiceRepository.class.cast(
                    org.springframework.web.context.support.WebApplicationContextUtils
                    .getRequiredWebApplicationContext(req.getServletContext())
                    .getBean(com.attijari.tijappointments.repository.ServiceRepository.class)
                );
                
        if (request.serviceId() != null && request.serviceId() != 0) {
            service = serviceRepo.findById(request.serviceId())
                    .orElseThrow(() -> new IllegalArgumentException("Service not found"));
        } else {
            // Default to LOAN_APPROVAL service
            service = serviceRepo.findAll().stream()
                    .filter(s -> "LOAN_APPROVAL".equals(s.getKey()))
                    .findFirst()
                    .orElseGet(() -> {
                        com.attijari.tijappointments.entity.Service newService = new com.attijari.tijappointments.entity.Service();
                        newService.setKey("LOAN_APPROVAL");
                        newService.setName("Approved Loan Request Appointment");
                        return serviceRepo.save(newService);
                    });
        }

        java.time.LocalDate date = java.time.LocalDate.parse(request.date());
        java.time.LocalTime time = parseTime(request.time());

        Appointment appointment = new Appointment();
        appointment.setUserId(request.userId());
        appointment.setService(service);
        appointment.setBranch(branch);
        appointment.setDate(date);
        appointment.setTime(time);
        appointment.setStatus("awaiting");
        appointment = appointmentRepository.save(appointment);

        auditService.log(admin, "APPOINTMENT_CREATED", "appointment", appointment.getId(), "For user: " + request.userId());

        return ResponseEntity.created(java.net.URI.create("/api/admin/appointments/" + appointment.getId()))
                .body(toDto(appointment, user));
    }

    private java.time.LocalTime parseTime(String timeStr) {
        if (timeStr.contains("AM") || timeStr.contains("PM")) {
            String[] parts = timeStr.replace(" AM", "").replace(" PM", "").trim().split(":");
            int hour = Integer.parseInt(parts[0]);
            int min = parts.length > 1 ? Integer.parseInt(parts[1]) : 0;
            if (timeStr.contains("PM") && hour != 12) hour += 12;
            if (timeStr.contains("AM") && hour == 12) hour = 0;
            return java.time.LocalTime.of(hour, min);
        }
        return java.time.LocalTime.parse(timeStr, java.time.format.DateTimeFormatter.ISO_LOCAL_TIME);
    }

    @PatchMapping("/appointments/{id}/status")
    @PreAuthorize("hasAnyRole('SUPER_ADMIN', 'CHEF_AGENCE', 'CHARGE', 'FRONT_OFFICE')")
    public ResponseEntity<AppointmentDto> updateStatus(@PathVariable Long id,
                                                       @Valid @RequestBody AppointmentStatusRequest request,
                                                       @AuthenticationPrincipal UserDetails userDetails) {
        String admin = userDetails != null ? userDetails.getUsername() : "unknown";
        return appointmentRepository.findById(id)
                .map(appointment -> {
                    appointment.setStatus(request.status());
                    appointmentRepository.save(appointment);
                    String details = "status → " + request.status();
                    auditService.log(admin, "APPOINTMENT_STATUS_UPDATED", "appointment", id, details);
                    UserRef user = userRefRepository.findById(appointment.getUserId()).orElse(null);
                    return ResponseEntity.ok(toDto(appointment, user));
                })
                .orElse(ResponseEntity.notFound().build());
    }

    private AppointmentDto toDto(Appointment a, UserRef user) {
        String userName = user != null ? user.getFullName() : "User #" + a.getUserId();
        String timeStr = a.getTime().getHour() < 12
                ? String.format("%02d:%02d AM", a.getTime().getHour() == 0 ? 12 : a.getTime().getHour(), a.getTime().getMinute())
                : String.format("%02d:%02d PM", a.getTime().getHour() == 12 ? 12 : a.getTime().getHour() - 12, a.getTime().getMinute());
        
        String description = "LOAN_APPROVAL".equals(a.getService().getKey())
                ? "Please attend this necessary appointment to speak with a bank representative regarding the final details and terms of your approved loan."
                : "";

        return new AppointmentDto(
                a.getId(),
                a.getUserId(),
                userName,
                a.getService().getName(),
                a.getBranch().getName(),
                a.getDate().toString(),
                timeStr,
                a.getStatus(),
                description
        );
    }
}

