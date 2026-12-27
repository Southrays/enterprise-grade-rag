-- ============================================
-- 1. PROFILES TABLE
-- ============================================

CREATE TABLE public.profiles (
    id UUID PRIMARY KEY
        REFERENCES auth.users(id)
        ON DELETE CASCADE,

    role VARCHAR(30) NOT NULL DEFAULT 'user',

    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    monthly_token_limit BIGINT NOT NULL DEFAULT 100000,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT ck_profiles_role
        CHECK (role IN ('user', 'admin', 'manager')),

    CONSTRAINT ck_profiles_token_limit
        CHECK (monthly_token_limit >= 0)
);


-- ============================================
-- 2. USAGE RECORDS TABLE
-- ============================================

CREATE TABLE public.usage_records (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    user_id UUID NOT NULL
        REFERENCES public.profiles(id)
        ON DELETE CASCADE,

    model_name VARCHAR(120) NOT NULL,

    input_tokens INTEGER NOT NULL DEFAULT 0,

    output_tokens INTEGER NOT NULL DEFAULT 0,

    total_tokens INTEGER NOT NULL,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT ck_usage_tokens_nonnegative
        CHECK (
            input_tokens >= 0
            AND output_tokens >= 0
            AND total_tokens >= 0
        ),

    CONSTRAINT ck_usage_total_tokens
        CHECK (total_tokens = input_tokens + output_tokens)
);


-- ============================================
-- 3. INDEX FOR USAGE QUERIES
-- ============================================

CREATE INDEX idx_usage_records_user_created_at
ON public.usage_records (user_id, created_at);


-- ============================================
-- 4. AUTOMATIC PROFILE CREATION
-- ============================================

CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
BEGIN

    INSERT INTO public.profiles (id)
    VALUES (NEW.id)
    ON CONFLICT (id) DO NOTHING;

    RETURN NEW;

END;
$$;


-- Create trigger on Supabase Auth users table

CREATE TRIGGER on_auth_user_created
AFTER INSERT ON auth.users
FOR EACH ROW
EXECUTE PROCEDURE public.handle_new_user();


-- ============================================
-- 5. ROW LEVEL SECURITY
-- ============================================

ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;

ALTER TABLE public.usage_records ENABLE ROW LEVEL SECURITY;


-- Remove default client access

REVOKE ALL ON TABLE public.profiles FROM anon, authenticated;

REVOKE ALL ON TABLE public.usage_records FROM anon, authenticated;


-- Allow authenticated users to read their own profile

GRANT SELECT ON TABLE public.profiles TO authenticated;

CREATE POLICY "Users can view their own profile"
ON public.profiles
FOR SELECT
TO authenticated
USING ((SELECT auth.uid()) = id);