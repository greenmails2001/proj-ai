-- ============================================================================
-- AI Permission Management Schema for Open WebUI
-- Version: 1.0.0
-- Created: 2026-01-27
--
-- Design principles:
-- 1. Keep existing user/group tables unchanged
-- 2. All new tables have aiaccess_* prefix
-- 3. RBAC model inspired by OpenProject + time-based from Oracle ERP
-- 4. Support tool/usecase level permissions
-- ============================================================================

-- ============================================================================
-- SECTION 1: CORE RESOURCE TABLES (Tools & UseCases)
-- ============================================================================

-- AI Tool Registry - Master table for all AI tools
CREATE TABLE IF NOT EXISTS aiaccess_tool (
    id VARCHAR(100) PRIMARY KEY,              -- Unique tool identifier (e.g., 'openproject_list_projects')
    code VARCHAR(20) NOT NULL,                -- Hierarchical code (e.g., '01.1.1')

    -- Display info
    name VARCHAR(200) NOT NULL,               -- English name
    name_vi VARCHAR(200),                     -- Vietnamese name
    description TEXT,
    description_vi TEXT,
    icon VARCHAR(50),                         -- Emoji or icon class

    -- Classification
    category_id VARCHAR(100),                 -- Reference to parent category/group
    source VARCHAR(50) NOT NULL DEFAULT 'mcp', -- mcp, langchain, custom, n8n
    source_detail VARCHAR(200),               -- e.g., 'openproject-mcp', 'vannaai'

    -- Technical info
    tool_function VARCHAR(200),               -- Actual function name in code
    module_path VARCHAR(300),                 -- Python module path

    -- Status
    status VARCHAR(20) DEFAULT 'active' CHECK (status IN ('draft', 'active', 'deprecated', 'disabled')),
    is_public BOOLEAN DEFAULT FALSE,          -- Available to all users without permission

    -- Metadata
    keywords TEXT[],                          -- For search
    tags TEXT[],

    -- Tracking
    execution_count BIGINT DEFAULT 0,
    last_executed_at TIMESTAMPTZ,

    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    created_by VARCHAR(255),
    updated_by VARCHAR(255)
);

CREATE INDEX IF NOT EXISTS idx_aiaccess_tool_code ON aiaccess_tool(code);
CREATE INDEX IF NOT EXISTS idx_aiaccess_tool_category ON aiaccess_tool(category_id);
CREATE INDEX IF NOT EXISTS idx_aiaccess_tool_source ON aiaccess_tool(source);
CREATE INDEX IF NOT EXISTS idx_aiaccess_tool_status ON aiaccess_tool(status);
CREATE INDEX IF NOT EXISTS idx_aiaccess_tool_keywords ON aiaccess_tool USING GIN(keywords);

-- AI Tool Category - Hierarchical grouping of tools
CREATE TABLE IF NOT EXISTS aiaccess_tool_category (
    id VARCHAR(100) PRIMARY KEY,
    code VARCHAR(20) NOT NULL,                -- e.g., '01', '01.1'

    name VARCHAR(200) NOT NULL,
    name_vi VARCHAR(200),
    description TEXT,
    description_vi TEXT,
    icon VARCHAR(50),

    parent_id VARCHAR(100) REFERENCES aiaccess_tool_category(id),
    level INTEGER DEFAULT 1,                  -- Depth in tree
    sort_order INTEGER DEFAULT 0,

    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_aiaccess_tool_category_parent ON aiaccess_tool_category(parent_id);
CREATE INDEX IF NOT EXISTS idx_aiaccess_tool_category_code ON aiaccess_tool_category(code);

-- AI UseCase Registry - Templates/Use cases that users can select
CREATE TABLE IF NOT EXISTS aiaccess_usecase (
    id VARCHAR(100) PRIMARY KEY,              -- Unique usecase identifier
    code VARCHAR(20) NOT NULL,                -- Hierarchical code (e.g., 'A1.1.1')

    -- Display info
    name VARCHAR(300) NOT NULL,
    name_vi VARCHAR(300),
    description TEXT,
    description_vi TEXT,
    icon VARCHAR(50),

    -- Classification
    category_id VARCHAR(100),
    domain VARCHAR(50),                       -- construction, finance, hr, etc.

    -- Template content
    query_template TEXT,                      -- Template with {placeholders}
    system_prompt TEXT,                       -- Optional system prompt override

    -- Tool binding
    required_tools TEXT[],                    -- Array of tool IDs this usecase needs
    optional_tools TEXT[],

    -- Status
    status VARCHAR(20) DEFAULT 'active' CHECK (status IN ('draft', 'active', 'deprecated', 'disabled')),
    is_public BOOLEAN DEFAULT FALSE,
    is_popular BOOLEAN DEFAULT FALSE,         -- Show in featured section

    -- Metadata
    keywords TEXT[],
    tags TEXT[],

    -- Tracking
    usage_count BIGINT DEFAULT 0,
    last_used_at TIMESTAMPTZ,

    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    created_by VARCHAR(255),
    updated_by VARCHAR(255)
);

CREATE INDEX IF NOT EXISTS idx_aiaccess_usecase_code ON aiaccess_usecase(code);
CREATE INDEX IF NOT EXISTS idx_aiaccess_usecase_category ON aiaccess_usecase(category_id);
CREATE INDEX IF NOT EXISTS idx_aiaccess_usecase_domain ON aiaccess_usecase(domain);
CREATE INDEX IF NOT EXISTS idx_aiaccess_usecase_status ON aiaccess_usecase(status);
CREATE INDEX IF NOT EXISTS idx_aiaccess_usecase_keywords ON aiaccess_usecase USING GIN(keywords);

-- AI UseCase Category - Hierarchical grouping
CREATE TABLE IF NOT EXISTS aiaccess_usecase_category (
    id VARCHAR(100) PRIMARY KEY,
    code VARCHAR(20) NOT NULL,

    name VARCHAR(200) NOT NULL,
    name_vi VARCHAR(200),
    description TEXT,
    description_vi TEXT,
    icon VARCHAR(50),

    parent_id VARCHAR(100) REFERENCES aiaccess_usecase_category(id),
    level INTEGER DEFAULT 1,
    sort_order INTEGER DEFAULT 0,

    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================================
-- SECTION 2: ROLE & PERMISSION TABLES (RBAC)
-- ============================================================================

-- AI Permission - Atomic permission definitions
CREATE TABLE IF NOT EXISTS aiaccess_permission (
    id VARCHAR(100) PRIMARY KEY,              -- e.g., 'tool.execute', 'usecase.view'

    name VARCHAR(200) NOT NULL,
    name_vi VARCHAR(200),
    description TEXT,
    description_vi TEXT,

    -- Classification
    resource_type VARCHAR(50) NOT NULL,       -- tool, usecase, admin, system
    action VARCHAR(50) NOT NULL,              -- view, execute, create, update, delete, manage

    -- Grouping for UI
    category VARCHAR(100),                    -- For grouping in permission matrix UI
    sort_order INTEGER DEFAULT 0,

    is_system BOOLEAN DEFAULT FALSE,          -- System permissions cannot be deleted

    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_aiaccess_permission_resource ON aiaccess_permission(resource_type);
CREATE INDEX IF NOT EXISTS idx_aiaccess_permission_action ON aiaccess_permission(action);

-- AI Role - Role definitions (like OpenProject roles)
CREATE TABLE IF NOT EXISTS aiaccess_role (
    id VARCHAR(100) PRIMARY KEY,              -- e.g., 'aiaccess_admin', 'aiaccess_user', 'aiaccess_viewer'

    name VARCHAR(200) NOT NULL,
    name_vi VARCHAR(200),
    description TEXT,
    description_vi TEXT,

    -- Role type (inspired by OpenProject)
    role_type VARCHAR(20) NOT NULL DEFAULT 'custom' CHECK (role_type IN (
        'system',      -- Built-in, cannot be deleted (admin, user, viewer)
        'global',      -- Application-wide role
        'custom'       -- User-created role
    )),

    -- Hierarchy
    parent_role_id VARCHAR(100) REFERENCES aiaccess_role(id),  -- For role inheritance
    priority INTEGER DEFAULT 50,              -- Higher = more privileged (for conflict resolution)

    is_default BOOLEAN DEFAULT FALSE,         -- Assigned to new users automatically
    is_active BOOLEAN DEFAULT TRUE,

    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    created_by VARCHAR(255)
);

CREATE INDEX IF NOT EXISTS idx_aiaccess_role_type ON aiaccess_role(role_type);
CREATE INDEX IF NOT EXISTS idx_aiaccess_role_default ON aiaccess_role(is_default) WHERE is_default = TRUE;

-- AI Role Permission - Many-to-Many: Role <-> Permission
CREATE TABLE IF NOT EXISTS aiaccess_role_permission (
    id SERIAL PRIMARY KEY,
    role_id VARCHAR(100) NOT NULL REFERENCES aiaccess_role(id) ON DELETE CASCADE,
    permission_id VARCHAR(100) NOT NULL REFERENCES aiaccess_permission(id) ON DELETE CASCADE,

    -- Grant type
    grant_type VARCHAR(20) DEFAULT 'allow' CHECK (grant_type IN ('allow', 'deny')),

    created_at TIMESTAMPTZ DEFAULT NOW(),
    created_by VARCHAR(255),

    UNIQUE(role_id, permission_id)
);

CREATE INDEX IF NOT EXISTS idx_aiaccess_role_permission_role ON aiaccess_role_permission(role_id);
CREATE INDEX IF NOT EXISTS idx_aiaccess_role_permission_perm ON aiaccess_role_permission(permission_id);

-- ============================================================================
-- SECTION 3: ASSIGNMENT TABLES (User/Group <-> Role/Resource)
-- ============================================================================

-- AI Group Role - Assign roles to groups (primary assignment method)
CREATE TABLE IF NOT EXISTS aiaccess_group_role (
    id SERIAL PRIMARY KEY,
    group_id VARCHAR(255) NOT NULL,           -- References "group".id
    role_id VARCHAR(100) NOT NULL REFERENCES aiaccess_role(id) ON DELETE CASCADE,

    -- Time-based validity (Oracle ERP style)
    valid_from TIMESTAMPTZ DEFAULT NOW(),
    valid_until TIMESTAMPTZ,                  -- NULL = no expiry

    -- Metadata
    reason TEXT,                              -- Why this role was assigned

    created_at TIMESTAMPTZ DEFAULT NOW(),
    created_by VARCHAR(255),

    UNIQUE(group_id, role_id)
);

CREATE INDEX IF NOT EXISTS idx_aiaccess_group_role_group ON aiaccess_group_role(group_id);
CREATE INDEX IF NOT EXISTS idx_aiaccess_group_role_role ON aiaccess_group_role(role_id);
CREATE INDEX IF NOT EXISTS idx_aiaccess_group_role_valid ON aiaccess_group_role(valid_from, valid_until);

-- AI User Role - Assign roles directly to users (override group roles)
CREATE TABLE IF NOT EXISTS aiaccess_user_role (
    id SERIAL PRIMARY KEY,
    user_id VARCHAR(255) NOT NULL,            -- References "user".id
    role_id VARCHAR(100) NOT NULL REFERENCES aiaccess_role(id) ON DELETE CASCADE,

    -- Time-based validity
    valid_from TIMESTAMPTZ DEFAULT NOW(),
    valid_until TIMESTAMPTZ,

    -- Override behavior
    is_override BOOLEAN DEFAULT FALSE,        -- TRUE = override group-inherited role

    reason TEXT,

    created_at TIMESTAMPTZ DEFAULT NOW(),
    created_by VARCHAR(255),

    UNIQUE(user_id, role_id)
);

CREATE INDEX IF NOT EXISTS idx_aiaccess_user_role_user ON aiaccess_user_role(user_id);
CREATE INDEX IF NOT EXISTS idx_aiaccess_user_role_role ON aiaccess_user_role(role_id);

-- AI Tool Permission - Specific permissions for individual tools
-- (Beyond role-based, for fine-grained control)
CREATE TABLE IF NOT EXISTS aiaccess_tool_access (
    id SERIAL PRIMARY KEY,
    tool_id VARCHAR(100) NOT NULL REFERENCES aiaccess_tool(id) ON DELETE CASCADE,

    -- Target (either group or user)
    target_type VARCHAR(10) NOT NULL CHECK (target_type IN ('group', 'user')),
    target_id VARCHAR(255) NOT NULL,          -- group.id or user.id

    -- Permission level
    access_level VARCHAR(20) NOT NULL DEFAULT 'execute' CHECK (access_level IN (
        'view',        -- Can see tool exists
        'execute',     -- Can use the tool
        'manage'       -- Can configure tool settings
    )),

    -- Grant type
    grant_type VARCHAR(20) DEFAULT 'allow' CHECK (grant_type IN ('allow', 'deny')),

    -- Time-based
    valid_from TIMESTAMPTZ DEFAULT NOW(),
    valid_until TIMESTAMPTZ,

    -- Restrictions
    max_daily_calls INTEGER,                  -- NULL = unlimited

    created_at TIMESTAMPTZ DEFAULT NOW(),
    created_by VARCHAR(255),

    UNIQUE(tool_id, target_type, target_id)
);

CREATE INDEX IF NOT EXISTS idx_aiaccess_tool_access_tool ON aiaccess_tool_access(tool_id);
CREATE INDEX IF NOT EXISTS idx_aiaccess_tool_access_target ON aiaccess_tool_access(target_type, target_id);

-- AI UseCase Permission - Specific permissions for usecases
CREATE TABLE IF NOT EXISTS aiaccess_usecase_access (
    id SERIAL PRIMARY KEY,
    usecase_id VARCHAR(100) NOT NULL REFERENCES aiaccess_usecase(id) ON DELETE CASCADE,

    target_type VARCHAR(10) NOT NULL CHECK (target_type IN ('group', 'user')),
    target_id VARCHAR(255) NOT NULL,

    access_level VARCHAR(20) NOT NULL DEFAULT 'execute' CHECK (access_level IN (
        'view',
        'execute',
        'manage'
    )),

    grant_type VARCHAR(20) DEFAULT 'allow' CHECK (grant_type IN ('allow', 'deny')),

    valid_from TIMESTAMPTZ DEFAULT NOW(),
    valid_until TIMESTAMPTZ,

    created_at TIMESTAMPTZ DEFAULT NOW(),
    created_by VARCHAR(255),

    UNIQUE(usecase_id, target_type, target_id)
);

CREATE INDEX IF NOT EXISTS idx_aiaccess_usecase_access_usecase ON aiaccess_usecase_access(usecase_id);
CREATE INDEX IF NOT EXISTS idx_aiaccess_usecase_access_target ON aiaccess_usecase_access(target_type, target_id);

-- ============================================================================
-- SECTION 4: EFFECTIVE PERMISSIONS CACHE
-- ============================================================================

-- AI Effective Permission - Materialized/cached effective permissions
CREATE TABLE IF NOT EXISTS aiaccess_effective_permission (
    id SERIAL PRIMARY KEY,
    user_id VARCHAR(255) NOT NULL,

    -- Resource
    resource_type VARCHAR(20) NOT NULL,       -- 'tool' or 'usecase'
    resource_id VARCHAR(100) NOT NULL,

    -- Computed effective permission
    effective_level VARCHAR(20) NOT NULL,     -- view, execute, manage, none

    -- How was this computed (for debugging)
    sources JSONB,                            -- Array of sources that contributed
    /*
    Example:
    [
        {"type": "role", "role_id": "aiaccess_admin", "via": "group:admins"},
        {"type": "direct", "access_id": 123, "level": "execute"}
    ]
    */

    -- Cache metadata
    computed_at TIMESTAMPTZ DEFAULT NOW(),
    expires_at TIMESTAMPTZ,
    is_valid BOOLEAN DEFAULT TRUE,

    UNIQUE(user_id, resource_type, resource_id)
);

CREATE INDEX IF NOT EXISTS idx_aiaccess_effective_perm_user ON aiaccess_effective_permission(user_id);
CREATE INDEX IF NOT EXISTS idx_aiaccess_effective_perm_resource ON aiaccess_effective_permission(resource_type, resource_id);
CREATE INDEX IF NOT EXISTS idx_aiaccess_effective_perm_valid ON aiaccess_effective_permission(is_valid) WHERE is_valid = TRUE;

-- ============================================================================
-- SECTION 5: AUDIT LOGGING
-- ============================================================================

-- AI Audit Log - Track all permission changes
CREATE TABLE IF NOT EXISTS aiaccess_audit_log (
    id BIGSERIAL PRIMARY KEY,

    -- What happened
    event_type VARCHAR(50) NOT NULL,          -- tool_created, role_assigned, permission_changed, etc.
    event_category VARCHAR(20) NOT NULL,      -- tool, usecase, role, permission, access

    -- Who did it
    actor_id VARCHAR(255),                    -- user.id who performed action
    actor_name VARCHAR(255),
    actor_ip VARCHAR(45),

    -- What was affected
    resource_type VARCHAR(50),
    resource_id VARCHAR(255),
    resource_name VARCHAR(300),

    -- Change details
    action VARCHAR(50) NOT NULL,              -- create, update, delete, assign, revoke
    old_value JSONB,
    new_value JSONB,
    change_summary TEXT,                      -- Human-readable summary

    -- Context
    session_id VARCHAR(255),
    request_id VARCHAR(255),

    -- Result
    was_successful BOOLEAN DEFAULT TRUE,
    error_message TEXT,

    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Partition by month for performance (optional, comment out if not needed)
-- CREATE INDEX idx_aiaccess_audit_log_created ON aiaccess_audit_log(created_at);

CREATE INDEX IF NOT EXISTS idx_aiaccess_audit_log_event ON aiaccess_audit_log(event_type);
CREATE INDEX IF NOT EXISTS idx_aiaccess_audit_log_actor ON aiaccess_audit_log(actor_id);
CREATE INDEX IF NOT EXISTS idx_aiaccess_audit_log_resource ON aiaccess_audit_log(resource_type, resource_id);
CREATE INDEX IF NOT EXISTS idx_aiaccess_audit_log_created ON aiaccess_audit_log(created_at DESC);

-- ============================================================================
-- SECTION 6: HELPER FUNCTIONS
-- ============================================================================

-- Function to compute effective permission for a user on a resource
CREATE OR REPLACE FUNCTION aiaccess_compute_effective_permission(
    p_user_id VARCHAR(255),
    p_resource_type VARCHAR(20),
    p_resource_id VARCHAR(100)
) RETURNS VARCHAR(20) AS $$
DECLARE
    v_level VARCHAR(20) := 'none';
    v_is_public BOOLEAN := FALSE;
    v_user_role VARCHAR(100);
    r_access RECORD;
BEGIN
    -- Check if resource is public
    IF p_resource_type = 'tool' THEN
        SELECT is_public INTO v_is_public FROM aiaccess_tool WHERE id = p_resource_id;
    ELSIF p_resource_type = 'usecase' THEN
        SELECT is_public INTO v_is_public FROM aiaccess_usecase WHERE id = p_resource_id;
    END IF;

    IF v_is_public THEN
        RETURN 'execute';
    END IF;

    -- Check direct user access (highest priority)
    IF p_resource_type = 'tool' THEN
        SELECT access_level INTO v_level
        FROM aiaccess_tool_access
        WHERE tool_id = p_resource_id
          AND target_type = 'user'
          AND target_id = p_user_id
          AND grant_type = 'allow'
          AND (valid_from IS NULL OR valid_from <= NOW())
          AND (valid_until IS NULL OR valid_until >= NOW())
        LIMIT 1;
    ELSIF p_resource_type = 'usecase' THEN
        SELECT access_level INTO v_level
        FROM aiaccess_usecase_access
        WHERE usecase_id = p_resource_id
          AND target_type = 'user'
          AND target_id = p_user_id
          AND grant_type = 'allow'
          AND (valid_from IS NULL OR valid_from <= NOW())
          AND (valid_until IS NULL OR valid_until >= NOW())
        LIMIT 1;
    END IF;

    IF v_level IS NOT NULL AND v_level != 'none' THEN
        RETURN v_level;
    END IF;

    -- Check group-based access
    -- Get user's groups from Open WebUI group table
    FOR r_access IN (
        SELECT COALESCE(ta.access_level, 'execute') as level
        FROM "group" g
        CROSS JOIN LATERAL jsonb_array_elements_text(g.user_ids) AS uid
        LEFT JOIN aiaccess_tool_access ta ON ta.target_type = 'group' AND ta.target_id = g.id AND ta.tool_id = p_resource_id
        LEFT JOIN aiaccess_usecase_access ua ON ua.target_type = 'group' AND ua.target_id = g.id AND ua.usecase_id = p_resource_id
        WHERE uid = p_user_id
          AND (
              (p_resource_type = 'tool' AND ta.grant_type = 'allow')
              OR (p_resource_type = 'usecase' AND ua.grant_type = 'allow')
          )
        LIMIT 1
    ) LOOP
        IF r_access.level IS NOT NULL THEN
            v_level := r_access.level;
        END IF;
    END LOOP;

    IF v_level IS NOT NULL AND v_level != 'none' THEN
        RETURN v_level;
    END IF;

    -- Check role-based permissions
    -- User direct roles
    SELECT 'execute' INTO v_level
    FROM aiaccess_user_role ur
    JOIN aiaccess_role r ON ur.role_id = r.id
    JOIN aiaccess_role_permission rp ON rp.role_id = r.id
    JOIN aiaccess_permission p ON rp.permission_id = p.id
    WHERE ur.user_id = p_user_id
      AND p.resource_type = p_resource_type
      AND p.action IN ('execute', 'manage')
      AND rp.grant_type = 'allow'
      AND (ur.valid_from IS NULL OR ur.valid_from <= NOW())
      AND (ur.valid_until IS NULL OR ur.valid_until >= NOW())
    LIMIT 1;

    IF v_level IS NOT NULL THEN
        RETURN v_level;
    END IF;

    -- Group roles
    SELECT 'execute' INTO v_level
    FROM "group" g
    CROSS JOIN LATERAL jsonb_array_elements_text(g.user_ids) AS uid
    JOIN aiaccess_group_role gr ON gr.group_id = g.id
    JOIN aiaccess_role r ON gr.role_id = r.id
    JOIN aiaccess_role_permission rp ON rp.role_id = r.id
    JOIN aiaccess_permission p ON rp.permission_id = p.id
    WHERE uid = p_user_id
      AND p.resource_type = p_resource_type
      AND p.action IN ('execute', 'manage')
      AND rp.grant_type = 'allow'
      AND (gr.valid_from IS NULL OR gr.valid_from <= NOW())
      AND (gr.valid_until IS NULL OR gr.valid_until >= NOW())
    LIMIT 1;

    RETURN COALESCE(v_level, 'none');
END;
$$ LANGUAGE plpgsql;

-- Function to refresh effective permissions for a user
CREATE OR REPLACE FUNCTION aiaccess_refresh_user_permissions(p_user_id VARCHAR(255))
RETURNS INTEGER AS $$
DECLARE
    v_count INTEGER := 0;
    r_tool RECORD;
    r_usecase RECORD;
BEGIN
    -- Invalidate existing cache
    UPDATE aiaccess_effective_permission
    SET is_valid = FALSE
    WHERE user_id = p_user_id;

    -- Recompute for all active tools
    FOR r_tool IN (SELECT id FROM aiaccess_tool WHERE status = 'active') LOOP
        INSERT INTO aiaccess_effective_permission (user_id, resource_type, resource_id, effective_level)
        VALUES (p_user_id, 'tool', r_tool.id, aiaccess_compute_effective_permission(p_user_id, 'tool', r_tool.id))
        ON CONFLICT (user_id, resource_type, resource_id)
        DO UPDATE SET
            effective_level = EXCLUDED.effective_level,
            computed_at = NOW(),
            is_valid = TRUE;
        v_count := v_count + 1;
    END LOOP;

    -- Recompute for all active usecases
    FOR r_usecase IN (SELECT id FROM aiaccess_usecase WHERE status = 'active') LOOP
        INSERT INTO aiaccess_effective_permission (user_id, resource_type, resource_id, effective_level)
        VALUES (p_user_id, 'usecase', r_usecase.id, aiaccess_compute_effective_permission(p_user_id, 'usecase', r_usecase.id))
        ON CONFLICT (user_id, resource_type, resource_id)
        DO UPDATE SET
            effective_level = EXCLUDED.effective_level,
            computed_at = NOW(),
            is_valid = TRUE;
        v_count := v_count + 1;
    END LOOP;

    RETURN v_count;
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- SECTION 7: DEFAULT DATA
-- ============================================================================

-- Insert default permissions
INSERT INTO aiaccess_permission (id, name, name_vi, resource_type, action, category, is_system, sort_order) VALUES
    -- Tool permissions
    ('tool.view', 'View Tools', 'Xem Tools', 'tool', 'view', 'Tools', TRUE, 1),
    ('tool.execute', 'Execute Tools', 'Thực thi Tools', 'tool', 'execute', 'Tools', TRUE, 2),
    ('tool.manage', 'Manage Tools', 'Quản lý Tools', 'tool', 'manage', 'Tools', TRUE, 3),

    -- UseCase permissions
    ('usecase.view', 'View UseCases', 'Xem Use Cases', 'usecase', 'view', 'UseCases', TRUE, 10),
    ('usecase.execute', 'Execute UseCases', 'Thực thi Use Cases', 'usecase', 'execute', 'UseCases', TRUE, 11),
    ('usecase.manage', 'Manage UseCases', 'Quản lý Use Cases', 'usecase', 'manage', 'UseCases', TRUE, 12),

    -- Admin permissions
    ('admin.users', 'Manage Users', 'Quản lý Users', 'admin', 'manage', 'Admin', TRUE, 20),
    ('admin.groups', 'Manage Groups', 'Quản lý Groups', 'admin', 'manage', 'Admin', TRUE, 21),
    ('admin.roles', 'Manage Roles', 'Quản lý Roles', 'admin', 'manage', 'Admin', TRUE, 22),
    ('admin.permissions', 'Manage Permissions', 'Quản lý Permissions', 'admin', 'manage', 'Admin', TRUE, 23),
    ('admin.audit', 'View Audit Logs', 'Xem Audit Logs', 'admin', 'view', 'Admin', TRUE, 24),

    -- System permissions
    ('system.settings', 'System Settings', 'Cài đặt hệ thống', 'system', 'manage', 'System', TRUE, 30)
ON CONFLICT (id) DO NOTHING;

-- Insert default roles
INSERT INTO aiaccess_role (id, name, name_vi, description, role_type, priority, is_default) VALUES
    ('aiaccess_admin', 'AI Administrator', 'Quản trị AI', 'Full access to all AI features', 'system', 100, FALSE),
    ('aiaccess_manager', 'AI Manager', 'Quản lý AI', 'Can manage tools and usecases', 'system', 80, FALSE),
    ('aiaccess_user', 'AI User', 'Người dùng AI', 'Can execute tools and usecases', 'system', 50, TRUE),
    ('aiaccess_viewer', 'AI Viewer', 'Người xem AI', 'Read-only access', 'system', 10, FALSE)
ON CONFLICT (id) DO NOTHING;

-- Assign permissions to roles
INSERT INTO aiaccess_role_permission (role_id, permission_id, grant_type) VALUES
    -- AI Admin - all permissions
    ('aiaccess_admin', 'tool.view', 'allow'),
    ('aiaccess_admin', 'tool.execute', 'allow'),
    ('aiaccess_admin', 'tool.manage', 'allow'),
    ('aiaccess_admin', 'usecase.view', 'allow'),
    ('aiaccess_admin', 'usecase.execute', 'allow'),
    ('aiaccess_admin', 'usecase.manage', 'allow'),
    ('aiaccess_admin', 'admin.users', 'allow'),
    ('aiaccess_admin', 'admin.groups', 'allow'),
    ('aiaccess_admin', 'admin.roles', 'allow'),
    ('aiaccess_admin', 'admin.permissions', 'allow'),
    ('aiaccess_admin', 'admin.audit', 'allow'),
    ('aiaccess_admin', 'system.settings', 'allow'),

    -- AI Manager
    ('aiaccess_manager', 'tool.view', 'allow'),
    ('aiaccess_manager', 'tool.execute', 'allow'),
    ('aiaccess_manager', 'tool.manage', 'allow'),
    ('aiaccess_manager', 'usecase.view', 'allow'),
    ('aiaccess_manager', 'usecase.execute', 'allow'),
    ('aiaccess_manager', 'usecase.manage', 'allow'),
    ('aiaccess_manager', 'admin.audit', 'allow'),

    -- AI User
    ('aiaccess_user', 'tool.view', 'allow'),
    ('aiaccess_user', 'tool.execute', 'allow'),
    ('aiaccess_user', 'usecase.view', 'allow'),
    ('aiaccess_user', 'usecase.execute', 'allow'),

    -- AI Viewer
    ('aiaccess_viewer', 'tool.view', 'allow'),
    ('aiaccess_viewer', 'usecase.view', 'allow')
ON CONFLICT (role_id, permission_id) DO NOTHING;

-- ============================================================================
-- SECTION 8: TRIGGERS FOR AUDIT LOGGING
-- ============================================================================

-- Generic audit trigger function
CREATE OR REPLACE FUNCTION aiaccess_audit_trigger()
RETURNS TRIGGER AS $$
DECLARE
    v_event_type VARCHAR(50);
    v_action VARCHAR(50);
    v_old_value JSONB;
    v_new_value JSONB;
BEGIN
    v_action := TG_OP;
    v_event_type := TG_TABLE_NAME || '_' || lower(TG_OP);

    IF TG_OP = 'INSERT' THEN
        v_new_value := row_to_json(NEW)::JSONB;
        v_old_value := NULL;
    ELSIF TG_OP = 'UPDATE' THEN
        v_old_value := row_to_json(OLD)::JSONB;
        v_new_value := row_to_json(NEW)::JSONB;
    ELSIF TG_OP = 'DELETE' THEN
        v_old_value := row_to_json(OLD)::JSONB;
        v_new_value := NULL;
    END IF;

    INSERT INTO aiaccess_audit_log (
        event_type, event_category, action,
        resource_type, resource_id,
        old_value, new_value
    ) VALUES (
        v_event_type,
        REPLACE(TG_TABLE_NAME, 'aiaccess_', ''),
        lower(TG_OP),
        TG_TABLE_NAME,
        COALESCE(NEW.id::TEXT, OLD.id::TEXT),
        v_old_value,
        v_new_value
    );

    RETURN COALESCE(NEW, OLD);
END;
$$ LANGUAGE plpgsql;

-- Apply audit triggers to key tables
DROP TRIGGER IF EXISTS aiaccess_tool_audit ON aiaccess_tool;
CREATE TRIGGER aiaccess_tool_audit
    AFTER INSERT OR UPDATE OR DELETE ON aiaccess_tool
    FOR EACH ROW EXECUTE FUNCTION aiaccess_audit_trigger();

DROP TRIGGER IF EXISTS aiaccess_usecase_audit ON aiaccess_usecase;
CREATE TRIGGER aiaccess_usecase_audit
    AFTER INSERT OR UPDATE OR DELETE ON aiaccess_usecase
    FOR EACH ROW EXECUTE FUNCTION aiaccess_audit_trigger();

DROP TRIGGER IF EXISTS aiaccess_role_audit ON aiaccess_role;
CREATE TRIGGER aiaccess_role_audit
    AFTER INSERT OR UPDATE OR DELETE ON aiaccess_role
    FOR EACH ROW EXECUTE FUNCTION aiaccess_audit_trigger();

DROP TRIGGER IF EXISTS aiaccess_role_permission_audit ON aiaccess_role_permission;
CREATE TRIGGER aiaccess_role_permission_audit
    AFTER INSERT OR UPDATE OR DELETE ON aiaccess_role_permission
    FOR EACH ROW EXECUTE FUNCTION aiaccess_audit_trigger();

DROP TRIGGER IF EXISTS aiaccess_group_role_audit ON aiaccess_group_role;
CREATE TRIGGER aiaccess_group_role_audit
    AFTER INSERT OR UPDATE OR DELETE ON aiaccess_group_role
    FOR EACH ROW EXECUTE FUNCTION aiaccess_audit_trigger();

DROP TRIGGER IF EXISTS aiaccess_user_role_audit ON aiaccess_user_role;
CREATE TRIGGER aiaccess_user_role_audit
    AFTER INSERT OR UPDATE OR DELETE ON aiaccess_user_role
    FOR EACH ROW EXECUTE FUNCTION aiaccess_audit_trigger();

-- Update timestamp trigger
CREATE OR REPLACE FUNCTION aiaccess_update_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS aiaccess_tool_timestamp ON aiaccess_tool;
CREATE TRIGGER aiaccess_tool_timestamp
    BEFORE UPDATE ON aiaccess_tool
    FOR EACH ROW EXECUTE FUNCTION aiaccess_update_timestamp();

DROP TRIGGER IF EXISTS aiaccess_usecase_timestamp ON aiaccess_usecase;
CREATE TRIGGER aiaccess_usecase_timestamp
    BEFORE UPDATE ON aiaccess_usecase
    FOR EACH ROW EXECUTE FUNCTION aiaccess_update_timestamp();

DROP TRIGGER IF EXISTS aiaccess_role_timestamp ON aiaccess_role;
CREATE TRIGGER aiaccess_role_timestamp
    BEFORE UPDATE ON aiaccess_role
    FOR EACH ROW EXECUTE FUNCTION aiaccess_update_timestamp();

-- ============================================================================
-- END OF SCHEMA
-- ============================================================================
