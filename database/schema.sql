CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

CREATE TYPE risk_level AS ENUM ('low', 'medium', 'high', 'critical');
CREATE TYPE agent_status AS ENUM ('idle', 'running', 'paused', 'completed', 'failed');
CREATE TYPE token_status AS ENUM ('active', 'expired', 'revoked', 'pending');
CREATE TYPE audit_action AS ENUM (
    'token_requested',
    'token_granted',
    'token_refreshed',
    'token_revoked',
    'token_denied',
    'agent_started',
    'agent_completed',
    'agent_failed',
    'agent_paused',
    'step_up_triggered',
    'step_up_completed',
    'step_up_failed',
    'consent_granted',
    'consent_revoked',
    'policy_violated',
    'async_auth_initiated',
    'async_auth_completed'
);

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    auth0_id VARCHAR(255) UNIQUE NOT NULL,
    email VARCHAR(255) NOT NULL,
    name VARCHAR(255),
    picture VARCHAR(512),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE connected_services (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    connection_name VARCHAR(255) NOT NULL,
    provider VARCHAR(255) NOT NULL,
    scopes TEXT[] DEFAULT '{}',
    status token_status DEFAULT 'active',
    last_used_at TIMESTAMP WITH TIME ZONE,
    token_expires_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(user_id, connection_name)
);

CREATE TABLE agent_sessions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    agent_type VARCHAR(100) NOT NULL,
    status agent_status DEFAULT 'idle',
    input_text TEXT,
    result JSONB,
    risk_level risk_level DEFAULT 'low',
    parent_session_id UUID REFERENCES agent_sessions(id),
    delegated_scopes TEXT[] DEFAULT '{}',
    started_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    completed_at TIMESTAMP WITH TIME ZONE,
    metadata JSONB DEFAULT '{}'
);

CREATE TABLE audit_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    session_id UUID REFERENCES agent_sessions(id),
    action audit_action NOT NULL,
    agent_type VARCHAR(100),
    connection_name VARCHAR(255),
    scopes_requested TEXT[] DEFAULT '{}',
    scopes_granted TEXT[] DEFAULT '{}',
    risk_level risk_level,
    details JSONB DEFAULT '{}',
    ip_address INET,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE guardrail_policies (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    connection_name VARCHAR(255),
    agent_type VARCHAR(100),
    conditions JSONB NOT NULL DEFAULT '{}',
    action VARCHAR(50) NOT NULL DEFAULT 'block',
    risk_override risk_level,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_audit_logs_user_id ON audit_logs(user_id);
CREATE INDEX idx_audit_logs_created_at ON audit_logs(created_at DESC);
CREATE INDEX idx_audit_logs_action ON audit_logs(action);
CREATE INDEX idx_agent_sessions_user_id ON agent_sessions(user_id);
CREATE INDEX idx_agent_sessions_status ON agent_sessions(status);
CREATE INDEX idx_connected_services_user_id ON connected_services(user_id);

INSERT INTO guardrail_policies (user_id, name, description, conditions, action, risk_override)
SELECT
    u.id,
    'Financial Transfer Protection',
    'Require step-up authentication for any financial transfer',
    '{"agent_type": "finance", "action_contains": ["transfer", "payment", "send money"]}'::jsonb,
    'step_up',
    'high'
FROM users u
ON CONFLICT DO NOTHING;