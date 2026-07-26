-- =========================================================
-- RENTAL INTELLIGENCE & CONTRACT MANAGEMENT SYSTEM
-- MODULE 1: PROJECT FOUNDATION & AUTHENTICATION
-- Database: MySQL 8.0+
-- File: 01_schema_auth.sql
-- =========================================================
-- This script creates the foundational auth/RBAC tables that
-- every other module (Customer, Contract, Equipment, Billing,
-- Service, Dehire, Documents, Notifications, Reports, AI) will
-- reference via foreign keys (created_by, updated_by, engineer_id, etc).
-- =========================================================

CREATE DATABASE IF NOT EXISTS rental_erp
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE rental_erp;

-- ---------------------------------------------------------
-- TABLE: roles
-- Fixed set of roles requested: Admin, Sales, Service, Accounts, Management
-- ---------------------------------------------------------
CREATE TABLE roles (
    role_id         INT AUTO_INCREMENT PRIMARY KEY,
    role_code       VARCHAR(20)  NOT NULL UNIQUE,   -- ADMIN, SALES, SERVICE, ACCOUNTS, MANAGEMENT
    role_name       VARCHAR(50)  NOT NULL,
    description     VARCHAR(255) DEFAULT NULL,
    is_active       TINYINT(1)   NOT NULL DEFAULT 1,
    created_at      TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ---------------------------------------------------------
-- TABLE: permissions
-- Granular permission catalogue. Modules are named after the
-- ERP modules in this build (customers, contracts, equipment, ...)
-- ---------------------------------------------------------
CREATE TABLE permissions (
    permission_id   INT AUTO_INCREMENT PRIMARY KEY,
    module_code     VARCHAR(50) NOT NULL,   -- e.g. 'contracts', 'billing', 'equipment'
    action_code     VARCHAR(20) NOT NULL,   -- 'view', 'create', 'edit', 'delete', 'approve', 'export'
    description     VARCHAR(255) DEFAULT NULL,
    UNIQUE KEY uq_module_action (module_code, action_code)
) ENGINE=InnoDB;

-- ---------------------------------------------------------
-- TABLE: role_permissions (many-to-many)
-- ---------------------------------------------------------
CREATE TABLE role_permissions (
    role_id         INT NOT NULL,
    permission_id   INT NOT NULL,
    PRIMARY KEY (role_id, permission_id),
    CONSTRAINT fk_rp_role       FOREIGN KEY (role_id)       REFERENCES roles(role_id)       ON DELETE CASCADE,
    CONSTRAINT fk_rp_permission FOREIGN KEY (permission_id) REFERENCES permissions(permission_id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------
-- TABLE: branches (referenced by users; also used later by Customer/Contract modules)
-- ---------------------------------------------------------
CREATE TABLE branches (
    branch_id       INT AUTO_INCREMENT PRIMARY KEY,
    branch_code     VARCHAR(20) NOT NULL UNIQUE,
    branch_name     VARCHAR(100) NOT NULL,
    region          VARCHAR(50) NOT NULL,
    is_active       TINYINT(1) NOT NULL DEFAULT 1
) ENGINE=InnoDB;

-- ---------------------------------------------------------
-- TABLE: users
-- ---------------------------------------------------------
CREATE TABLE users (
    user_id         INT AUTO_INCREMENT PRIMARY KEY,
    employee_code   VARCHAR(20)  NOT NULL UNIQUE,
    full_name       VARCHAR(100) NOT NULL,
    email           VARCHAR(120) NOT NULL UNIQUE,
    mobile          VARCHAR(20)  DEFAULT NULL,
    password_hash   VARCHAR(255) NOT NULL,          -- bcrypt hash, never plaintext
    role_id         INT NOT NULL,
    branch_id       INT DEFAULT NULL,
    designation     VARCHAR(100) DEFAULT NULL,
    is_active       TINYINT(1)  NOT NULL DEFAULT 1,
    must_reset_pwd  TINYINT(1)  NOT NULL DEFAULT 0,
    last_login_at   DATETIME    DEFAULT NULL,
    failed_login_count TINYINT NOT NULL DEFAULT 0,
    locked_until    DATETIME    DEFAULT NULL,
    created_at      TIMESTAMP   NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP   NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_users_role    FOREIGN KEY (role_id)   REFERENCES roles(role_id),
    CONSTRAINT fk_users_branch  FOREIGN KEY (branch_id) REFERENCES branches(branch_id)
) ENGINE=InnoDB;

-- ---------------------------------------------------------
-- TABLE: refresh_tokens
-- Supports JWT access + refresh token rotation, and remote logout / revoke.
-- ---------------------------------------------------------
CREATE TABLE refresh_tokens (
    token_id        BIGINT AUTO_INCREMENT PRIMARY KEY,
    user_id         INT NOT NULL,
    token_hash      VARCHAR(255) NOT NULL,   -- sha256 hash of refresh token, never store raw
    issued_at       DATETIME NOT NULL,
    expires_at      DATETIME NOT NULL,
    revoked_at      DATETIME DEFAULT NULL,
    ip_address      VARCHAR(45) DEFAULT NULL,
    user_agent      VARCHAR(255) DEFAULT NULL,
    CONSTRAINT fk_rt_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    INDEX idx_rt_user (user_id),
    INDEX idx_rt_expiry (expires_at)
) ENGINE=InnoDB;

-- ---------------------------------------------------------
-- TABLE: audit_log
-- Generic audit trail used across ALL future modules
-- (contract changes, billing edits, dehire approvals, etc.)
-- ---------------------------------------------------------
CREATE TABLE audit_log (
    audit_id        BIGINT AUTO_INCREMENT PRIMARY KEY,
    user_id         INT DEFAULT NULL,
    module_code     VARCHAR(50) NOT NULL,
    action_code     VARCHAR(20) NOT NULL,
    record_id       VARCHAR(50) DEFAULT NULL,
    details         JSON DEFAULT NULL,
    ip_address      VARCHAR(45) DEFAULT NULL,
    created_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_audit_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE SET NULL,
    INDEX idx_audit_module (module_code),
    INDEX idx_audit_created (created_at)
) ENGINE=InnoDB;

-- =========================================================
-- SEED DATA (dummy data for testing Module 1)
-- =========================================================

INSERT INTO roles (role_code, role_name, description) VALUES
('ADMIN',      'Administrator', 'Full system access, user & role management, settings'),
('SALES',      'Sales',         'Customer & contract management, renewals'),
('SERVICE',    'Service',       'Equipment service, breakdowns, dehire inspections'),
('ACCOUNTS',   'Accounts',      'Billing, invoicing, collections'),
('MANAGEMENT', 'Management',    'Read-only cross-branch dashboards & reports');

INSERT INTO branches (branch_code, branch_name, region) VALUES
('BLR', 'Bangalore Branch', 'South'),
('MUM', 'Mumbai Branch',    'West'),
('DEL', 'Delhi Branch',     'North'),
('CHN', 'Chennai Branch',   'South');

-- Core permission catalogue (extended further in later modules)
INSERT INTO permissions (module_code, action_code, description) VALUES
('users',      'view',   'View users'),
('users',      'create', 'Create users'),
('users',      'edit',   'Edit users'),
('users',      'delete', 'Deactivate users'),
('settings',   'view',   'View settings'),
('settings',   'edit',   'Edit company/system settings'),
('dashboard',  'view',   'View dashboard');

-- Admin gets every permission defined so far
INSERT INTO role_permissions (role_id, permission_id)
SELECT (SELECT role_id FROM roles WHERE role_code = 'ADMIN'), permission_id FROM permissions;

-- Management: dashboard + read-only
INSERT INTO role_permissions (role_id, permission_id)
SELECT (SELECT role_id FROM roles WHERE role_code = 'MANAGEMENT'), permission_id
FROM permissions WHERE action_code = 'view';

-- Dummy users. Password for ALL demo users is: Passw0rd!
-- (bcrypt hash generated at app start via seed script — see seed_data.py)
-- Placeholder hashes below are replaced by backend/seed_data.py on first run.
INSERT INTO users (employee_code, full_name, email, mobile, password_hash, role_id, branch_id, designation) VALUES
('EMP001', 'Arvind Rao',     'arvind.admin@rentalerp.com',   '9900011111', '__REPLACED_BY_SEED_SCRIPT__', (SELECT role_id FROM roles WHERE role_code='ADMIN'),      (SELECT branch_id FROM branches WHERE branch_code='BLR'), 'System Administrator'),
('EMP002', 'Priya Menon',    'priya.sales@rentalerp.com',    '9900022222', '__REPLACED_BY_SEED_SCRIPT__', (SELECT role_id FROM roles WHERE role_code='SALES'),      (SELECT branch_id FROM branches WHERE branch_code='BLR'), 'Sales Engineer'),
('EMP003', 'Suresh Kumar',   'suresh.service@rentalerp.com', '9900033333', '__REPLACED_BY_SEED_SCRIPT__', (SELECT role_id FROM roles WHERE role_code='SERVICE'),    (SELECT branch_id FROM branches WHERE branch_code='MUM'), 'Service Engineer'),
('EMP004', 'Kavitha Iyer',   'kavitha.accounts@rentalerp.com','9900044444','__REPLACED_BY_SEED_SCRIPT__', (SELECT role_id FROM roles WHERE role_code='ACCOUNTS'),   (SELECT branch_id FROM branches WHERE branch_code='DEL'), 'Accounts Manager'),
('EMP005', 'Vikram Shah',    'vikram.mgmt@rentalerp.com',    '9900055555', '__REPLACED_BY_SEED_SCRIPT__', (SELECT role_id FROM roles WHERE role_code='MANAGEMENT'), (SELECT branch_id FROM branches WHERE branch_code='MUM'), 'Regional Manager');
