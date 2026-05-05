package com.attijari.tijauth.service;

import com.attijari.tijauth.dto.LoginRequest;
import com.attijari.tijauth.dto.LoginResponse;
import com.attijari.tijauth.dto.RegisterRequest;
import com.attijari.tijauth.entity.AdminRole;
import com.attijari.tijauth.entity.User;
import com.attijari.tijauth.repository.UserRepository;
import com.attijari.tijauth.security.JwtUtil;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;

@Service
public class AuthService {

    private final UserRepository userRepository;
    private final PasswordEncoder passwordEncoder;
    private final JwtUtil jwtUtil;
    private final AuditService auditService;

    public AuthService(UserRepository userRepository,
                       PasswordEncoder passwordEncoder,
                       JwtUtil jwtUtil,
                       AuditService auditService) {
        this.userRepository = userRepository;
        this.passwordEncoder = passwordEncoder;
        this.jwtUtil = jwtUtil;
        this.auditService = auditService;
    }

    public LoginResponse login(LoginRequest request) {
        User user = userRepository.findByAuthenticator(request.getAuthenticator())
                .orElseThrow(() -> new IllegalArgumentException("Invalid authenticator or password"));
        if (!passwordEncoder.matches(request.getPassword(), user.getPasswordHash())) {
            throw new IllegalArgumentException("Invalid authenticator or password");
        }
        // Soft-delete check: inactive users cannot log in
        if ("inactive".equals(user.getStatus())) {
            throw new IllegalArgumentException("Account is deactivated. Please contact your branch.");
        }
        if (AdminRole.isAdminRole(user.getRole())) {
            auditService.log(user.getAuthenticator(), "ADMIN_LOGIN", null, null, null);
        }
        // SUPER_ADMIN sees everything — agencyId must be null so downstream filters don't restrict them.
        // For all other admin roles, embed their agency so data is scoped to their branch.
        Long agencyId = "SUPER_ADMIN".equals(user.getRole())
                ? null
                : (user.getMasterAgency() != null ? user.getMasterAgency().getId() : null);
        String token = jwtUtil.generateToken(user.getId(), user.getAuthenticator(), user.getRole(), agencyId);
        String masterAgencyName = user.getMasterAgency() != null ? user.getMasterAgency().getName() : null;
        LoginResponse.UserDto userDto = new LoginResponse.UserDto(
                user.getId(),
                user.getAuthenticator(),
                user.getRole(),
                user.getFirstName(),
                user.getLastName(),
                user.getEmail(),
                user.getPhone(),
                user.getAddress(),
                user.getProfilePicture(),
                masterAgencyName
        );
        return new LoginResponse(token, jwtUtil.getExpirationMs(), userDto);
    }

    /**
     * Login endpoint exclusively for bank clients (USER role).
     * Admin accounts are rejected with a clear error message.
     */
    public LoginResponse loginUser(LoginRequest request) {
        User user = userRepository.findByAuthenticator(request.getAuthenticator())
                .orElseThrow(() -> new IllegalArgumentException("Invalid authenticator or password"));
        if (!passwordEncoder.matches(request.getPassword(), user.getPasswordHash())) {
            throw new IllegalArgumentException("Invalid authenticator or password");
        }
        if ("inactive".equals(user.getStatus())) {
            throw new IllegalArgumentException("Account is deactivated. Please contact your branch.");
        }
        // Admins are not allowed to log in through the client portal
        if (AdminRole.isAdminRole(user.getRole())) {
            throw new IllegalArgumentException("Admin accounts cannot access the client portal. Please use the admin dashboard.");
        }
        String token = jwtUtil.generateToken(user.getId(), user.getAuthenticator(), user.getRole(), null);
        String masterAgencyName = user.getMasterAgency() != null ? user.getMasterAgency().getName() : null;
        LoginResponse.UserDto userDto = new LoginResponse.UserDto(
                user.getId(),
                user.getAuthenticator(),
                user.getRole(),
                user.getFirstName(),
                user.getLastName(),
                user.getEmail(),
                user.getPhone(),
                user.getAddress(),
                user.getProfilePicture(),
                masterAgencyName
        );
        return new LoginResponse(token, jwtUtil.getExpirationMs(), userDto);
    }

    public LoginResponse register(RegisterRequest request) {
        if (userRepository.existsByAuthenticator(request.getAuthenticator())) {
            throw new IllegalArgumentException("Authenticator already registered");
        }
        User user = new User();
        user.setAuthenticator(request.getAuthenticator());
        user.setPasswordHash(passwordEncoder.encode(request.getPassword()));
        user.setRole(request.getRole() != null ? request.getRole() : "USER");
        user = userRepository.save(user);
        String token = jwtUtil.generateToken(user.getId(), user.getAuthenticator(), user.getRole(), null);
        LoginResponse.UserDto userDto = new LoginResponse.UserDto(
                user.getId(),
                user.getAuthenticator(),
                user.getRole(),
                user.getFirstName(),
                user.getLastName(),
                user.getEmail(),
                user.getPhone(),
                user.getAddress(),
                user.getProfilePicture(),
                null
        );
        return new LoginResponse(token, jwtUtil.getExpirationMs(), userDto);
    }
}
