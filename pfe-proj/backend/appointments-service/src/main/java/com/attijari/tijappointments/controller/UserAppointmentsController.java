package com.attijari.tijappointments.controller;

import com.attijari.tijappointments.dto.AppointmentCreateRequest;
import com.attijari.tijappointments.dto.AppointmentDto;
import com.attijari.tijappointments.dto.AppointmentStatusRequest;
import com.attijari.tijappointments.entity.Appointment;
import com.attijari.tijappointments.entity.Branch;
import com.attijari.tijappointments.entity.Service;
import com.attijari.tijappointments.repository.AppointmentRepository;
import com.attijari.tijappointments.repository.BranchRepository;
import com.attijari.tijappointments.repository.ServiceRepository;
import com.attijari.tijappointments.security.JwtUtil;
import jakarta.validation.Valid;
import org.springframework.data.domain.Sort;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

import java.net.URI;
import java.time.LocalDate;
import java.time.LocalTime;
import java.time.format.DateTimeFormatter;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/user")
public class UserAppointmentsController {

    private final AppointmentRepository appointmentRepository;
    private final ServiceRepository serviceRepository;
    private final BranchRepository branchRepository;
    private final JwtUtil jwtUtil;

    public UserAppointmentsController(AppointmentRepository appointmentRepository,
                                      ServiceRepository serviceRepository,
                                      BranchRepository branchRepository,
                                      JwtUtil jwtUtil) {
        this.appointmentRepository = appointmentRepository;
        this.serviceRepository = serviceRepository;
        this.branchRepository = branchRepository;
        this.jwtUtil = jwtUtil;
    }

    @GetMapping("/appointments")
    @PreAuthorize("hasAnyRole('USER', 'ADMIN')")
    public ResponseEntity<List<AppointmentDto>> listMyAppointments(
            @RequestHeader(value = "Authorization", required = false) String authHeader) {
        Long userId = getUserIdFromToken(authHeader);
        List<Appointment> appointments = appointmentRepository.findByUserId(userId,
                Sort.by(Sort.Order.desc("createdAt").with(Sort.NullHandling.NULLS_LAST)));
        List<AppointmentDto> dtos = appointments.stream()
                .map(this::toDto)
                .toList();
        return ResponseEntity.ok(dtos);
    }

    @PostMapping("/appointments")
    @PreAuthorize("hasAnyRole('USER', 'ADMIN')")
    public ResponseEntity<AppointmentDto> bookAppointment(
            @RequestHeader(value = "Authorization", required = false) String authHeader,
            @Valid @RequestBody AppointmentCreateRequest request) {
        Long userId = getUserIdFromToken(authHeader);
        Service service = serviceRepository.findById(request.serviceId())
                .orElseThrow(() -> new IllegalArgumentException("Service not found"));
        Branch branch = branchRepository.findById(request.branchId())
                .orElseThrow(() -> new IllegalArgumentException("Branch not found"));

        LocalDate date = LocalDate.parse(request.date());
        LocalTime time = parseTime(request.time());

        Appointment appointment = new Appointment();
        appointment.setUserId(userId);
        appointment.setService(service);
        appointment.setBranch(branch);
        appointment.setDate(date);
        appointment.setTime(time);
        appointment.setStatus("awaiting");
        appointment = appointmentRepository.save(appointment);

        return ResponseEntity.created(URI.create("/api/user/appointments/" + appointment.getId()))
                .body(toDto(appointment));
    }

    @PatchMapping("/appointments/{id}/status")
    @PreAuthorize("hasAnyRole('USER', 'ADMIN')")
    public ResponseEntity<?> updateMyAppointmentStatus(
            @PathVariable Long id,
            @Valid @RequestBody AppointmentStatusRequest request,
            @RequestHeader(value = "Authorization", required = false) String authHeader) {
        Long userId = getUserIdFromToken(authHeader);
        if (!"cancelled".equals(request.status())) {
            return ResponseEntity.badRequest()
                    .body(Map.of("message", "Users can only cancel appointments (status: cancelled)"));
        }
        return appointmentRepository.findById(id)
                .map(appointment -> {
                    if (!appointment.getUserId().equals(userId)) {
                        return ResponseEntity.status(403).build();
                    }
                    if (!"awaiting".equals(appointment.getStatus())) {
                        return ResponseEntity.badRequest()
                                .body(Map.of("message", "Only awaiting appointments can be cancelled by user"));
                    }
                    appointment.setStatus("cancelled");
                    appointmentRepository.save(appointment);
                    return ResponseEntity.ok(toDto(appointment));
                })
                .orElse(ResponseEntity.notFound().build());
    }

    private Long getUserIdFromToken(String authHeader) {
        if (authHeader == null || !authHeader.startsWith("Bearer ")) {
            throw new IllegalStateException("No token");
        }
        String token = authHeader.substring(7);
        String subject = jwtUtil.parseToken(token).getSubject();
        return Long.parseLong(subject);
    }

    private LocalTime parseTime(String timeStr) {
        if (timeStr.contains("AM") || timeStr.contains("PM")) {
            String[] parts = timeStr.replace(" AM", "").replace(" PM", "").trim().split(":");
            int hour = Integer.parseInt(parts[0]);
            int min = parts.length > 1 ? Integer.parseInt(parts[1]) : 0;
            if (timeStr.contains("PM") && hour != 12) hour += 12;
            if (timeStr.contains("AM") && hour == 12) hour = 0;
            return LocalTime.of(hour, min);
        }
        return LocalTime.parse(timeStr, DateTimeFormatter.ISO_LOCAL_TIME);
    }

    private AppointmentDto toDto(Appointment a) {
        String timeStr = a.getTime().getHour() < 12
                ? String.format("%02d:%02d AM", a.getTime().getHour() == 0 ? 12 : a.getTime().getHour(), a.getTime().getMinute())
                : String.format("%02d:%02d PM", a.getTime().getHour() == 12 ? 12 : a.getTime().getHour() - 12, a.getTime().getMinute());
                
        String description = "LOAN_APPROVAL".equals(a.getService().getKey())
                ? "Please attend this necessary appointment to speak with a bank representative regarding the final details and terms of your approved loan."
                : "";

        return new AppointmentDto(
                a.getId(),
                a.getUserId(),
                null,
                a.getService().getName(),
                a.getBranch().getName(),
                a.getDate().toString(),
                timeStr,
                a.getStatus(),
                description
        );
    }
}

