-- AI-Docs Database Schema
-- Run this SQL to create the aidocs tables

-- =============================================
-- Table: aidocs_folder
-- Document folders/categories with hierarchy
-- =============================================
CREATE TABLE IF NOT EXISTS aidocs_folder (
    id VARCHAR(100) PRIMARY KEY,
    code VARCHAR(100) NOT NULL UNIQUE,
    name VARCHAR(300) NOT NULL,
    name_vi VARCHAR(300),
    description TEXT,
    description_vi TEXT,
    icon VARCHAR(50) DEFAULT '📁',
    root_path VARCHAR(500) NOT NULL,
    parent_id VARCHAR(100) REFERENCES aidocs_folder(id),
    level INTEGER NOT NULL DEFAULT 1,
    sort_order INTEGER NOT NULL DEFAULT 0,
    is_session_folder BOOLEAN NOT NULL DEFAULT FALSE,
    is_public BOOLEAN NOT NULL DEFAULT TRUE,
    file_count INTEGER NOT NULL DEFAULT 0,
    total_size BIGINT NOT NULL DEFAULT 0,
    meta JSONB,
    created_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ,
    synced_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_aidocs_folder_parent ON aidocs_folder(parent_id);
CREATE INDEX IF NOT EXISTS idx_aidocs_folder_code ON aidocs_folder(code);
CREATE INDEX IF NOT EXISTS idx_aidocs_folder_root_path ON aidocs_folder(root_path);

-- =============================================
-- Table: aidocs_file
-- Individual files with metadata
-- =============================================
CREATE TABLE IF NOT EXISTS aidocs_file (
    id VARCHAR(100) PRIMARY KEY,
    folder_id VARCHAR(100) NOT NULL REFERENCES aidocs_folder(id),
    filename VARCHAR(300) NOT NULL,
    title VARCHAR(300),
    title_vi VARCHAR(300),
    description TEXT,
    file_path VARCHAR(1000) NOT NULL,
    file_type VARCHAR(20) NOT NULL DEFAULT 'other',
    file_extension VARCHAR(20),
    mime_type VARCHAR(100),
    preview_method VARCHAR(50) NOT NULL DEFAULT 'download_only',
    file_size BIGINT NOT NULL DEFAULT 0,
    content_hash VARCHAR(64),
    version INTEGER NOT NULL DEFAULT 1,
    view_count INTEGER NOT NULL DEFAULT 0,
    download_count INTEGER NOT NULL DEFAULT 0,
    is_public BOOLEAN NOT NULL DEFAULT TRUE,
    meta JSONB,
    created_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ,
    synced_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_aidocs_file_folder ON aidocs_file(folder_id);
CREATE INDEX IF NOT EXISTS idx_aidocs_file_path ON aidocs_file(file_path);
CREATE INDEX IF NOT EXISTS idx_aidocs_file_type ON aidocs_file(file_type);

-- =============================================
-- Table: aidocs_access
-- Permission assignments
-- =============================================
CREATE TABLE IF NOT EXISTS aidocs_access (
    id VARCHAR(100) PRIMARY KEY,
    resource_type VARCHAR(20) NOT NULL,  -- folder/file
    resource_id VARCHAR(100) NOT NULL,
    target_type VARCHAR(20) NOT NULL,    -- group/user
    target_id VARCHAR(100) NOT NULL,
    access_level VARCHAR(20) NOT NULL DEFAULT 'view',  -- view/download/manage
    granted_by VARCHAR(100),
    granted_at TIMESTAMPTZ,
    expires_at TIMESTAMPTZ,
    meta JSONB
);

CREATE INDEX IF NOT EXISTS idx_aidocs_access_resource ON aidocs_access(resource_type, resource_id);
CREATE INDEX IF NOT EXISTS idx_aidocs_access_target ON aidocs_access(target_type, target_id);

-- =============================================
-- Table: aidocs_audit_log
-- Access audit trail
-- =============================================
CREATE TABLE IF NOT EXISTS aidocs_audit_log (
    id VARCHAR(100) PRIMARY KEY,
    event_type VARCHAR(50) NOT NULL,  -- file_view, file_download, etc.
    resource_type VARCHAR(20) NOT NULL,
    resource_id VARCHAR(100) NOT NULL,
    resource_name VARCHAR(300),
    actor_id VARCHAR(100) NOT NULL,
    actor_name VARCHAR(200),
    actor_ip VARCHAR(50),
    user_agent VARCHAR(500),
    details JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_aidocs_audit_event ON aidocs_audit_log(event_type);
CREATE INDEX IF NOT EXISTS idx_aidocs_audit_resource ON aidocs_audit_log(resource_type, resource_id);
CREATE INDEX IF NOT EXISTS idx_aidocs_audit_actor ON aidocs_audit_log(actor_id);
CREATE INDEX IF NOT EXISTS idx_aidocs_audit_created ON aidocs_audit_log(created_at);

-- =============================================
-- Insert root folder
-- =============================================
INSERT INTO aidocs_folder (id, code, name, name_vi, description, root_path, level, sort_order, is_public, created_at, updated_at)
VALUES (
    'root',
    'root',
    'Documents',
    'Tài liệu',
    'Root folder for all documents',
    '',
    0,
    0,
    TRUE,
    NOW(),
    NOW()
) ON CONFLICT (id) DO NOTHING;

-- Success message
SELECT 'AI-Docs tables created successfully!' as result;
