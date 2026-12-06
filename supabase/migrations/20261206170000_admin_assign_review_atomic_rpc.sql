-- Migration: Hybrid Admin Override cho điều phối chấm bài (atomic RPC + transaction-local capacity override)
-- Đảm bảo auto-dispatch và INSERT thông thường vẫn bị check_expert_capacity() khóa cứng theo trần max_active_reviews,
-- chỉ duy nhất admin_assign_review_atomic() (chỉ service_role được EXECUTE) mới bật app.admin_capacity_override trong phạm vi transaction.

CREATE OR REPLACE FUNCTION public.check_expert_capacity() RETURNS trigger
LANGUAGE plpgsql SET search_path = '' AS $$
DECLARE
  cap smallint;
  open_count integer;
BEGIN
  IF current_setting('app.admin_capacity_override', true) = '1' THEN
    RETURN NEW;
  END IF;

  SELECT max_active_reviews INTO cap FROM public.expert_profiles WHERE user_id = NEW.expert_id FOR UPDATE;
  SELECT count(*) INTO open_count FROM public.review_assignments
  WHERE expert_id = NEW.expert_id AND ended_at IS NULL;
  IF open_count >= cap THEN
    RAISE EXCEPTION 'Expert % is at maximum load (%)', NEW.expert_id, cap USING ERRCODE = 'check_violation';
  END IF;
  RETURN NEW;
END $$;

CREATE OR REPLACE FUNCTION public.admin_assign_review_atomic(
  p_request_id uuid,
  p_target_expert_id uuid,
  p_admin_user_id uuid,
  p_due_at timestamptz,
  p_note text DEFAULT NULL
) RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
DECLARE
  v_attempt_id uuid;
  v_req_status public.review_status;
  v_cap smallint;
  v_is_active boolean;
  v_previous_expert_id uuid;
  v_reassigned boolean;
  v_open_count integer;
  v_capacity_override boolean;
  v_assignment_id uuid;
  v_close_note text;
BEGIN
  SELECT attempt_id, status
  INTO v_attempt_id, v_req_status
  FROM public.review_requests
  WHERE id = p_request_id
  FOR UPDATE;

  IF NOT FOUND THEN
    RAISE EXCEPTION 'REVIEW_REQUEST_NOT_FOUND' USING ERRCODE = 'no_data_found';
  END IF;

  IF v_req_status IN ('completed', 'cancelled') THEN
    RAISE EXCEPTION 'REVIEW_REQUEST_CLOSED' USING ERRCODE = 'check_violation';
  END IF;

  SELECT max_active_reviews
  INTO v_cap
  FROM public.expert_profiles
  WHERE user_id = p_target_expert_id
  FOR UPDATE;

  IF NOT FOUND THEN
    RAISE EXCEPTION 'EXPERT_NOT_FOUND' USING ERRCODE = 'no_data_found';
  END IF;

  SELECT is_active
  INTO v_is_active
  FROM public.profiles
  WHERE id = p_target_expert_id;

  IF NOT FOUND OR v_is_active IS NOT TRUE THEN
    RAISE EXCEPTION 'EXPERT_INACTIVE' USING ERRCODE = 'check_violation';
  END IF;

  SELECT expert_id
  INTO v_previous_expert_id
  FROM public.review_assignments
  WHERE request_id = p_request_id
    AND ended_at IS NULL
  LIMIT 1
  FOR UPDATE;

  v_reassigned := (v_previous_expert_id IS NOT NULL);
  IF v_reassigned AND v_previous_expert_id = p_target_expert_id THEN
    RAISE EXCEPTION 'ALREADY_ASSIGNED_TO_EXPERT' USING ERRCODE = 'check_violation';
  END IF;

  SELECT count(*)::integer
  INTO v_open_count
  FROM public.review_assignments
  WHERE expert_id = p_target_expert_id
    AND ended_at IS NULL;

  v_capacity_override := (v_cap IS NOT NULL AND v_open_count >= v_cap);

  IF v_reassigned THEN
    v_close_note := COALESCE(
      NULLIF(btrim(p_note), ''),
      'Admin điều phối lại (' || left(p_admin_user_id::text, 8) || ')'
    );
    UPDATE public.review_assignments
    SET ended_at = now(),
        end_reason = 'reassigned'::public.assignment_end,
        reassigned_by = p_admin_user_id,
        admin_role = 'admin'::public.user_role,
        note = v_close_note
    WHERE request_id = p_request_id
      AND ended_at IS NULL;
  END IF;

  -- Chỉ cho phép vượt trần tải trong đúng transaction Admin Override này
  PERFORM set_config('app.admin_capacity_override', '1', true);

  INSERT INTO public.review_assignments (
    request_id,
    attempt_id,
    expert_id,
    assigned_at,
    due_at
  ) VALUES (
    p_request_id,
    v_attempt_id,
    p_target_expert_id,
    now(),
    p_due_at
  )
  RETURNING id INTO v_assignment_id;

  UPDATE public.review_requests
  SET status = 'assigned'::public.review_status
  WHERE id = p_request_id;

  RETURN jsonb_build_object(
    'assignment_id', v_assignment_id,
    'attempt_id', v_attempt_id,
    'previous_expert_id', v_previous_expert_id,
    'reassigned', v_reassigned,
    'capacity_override', v_capacity_override,
    'expert_active_load_before', v_open_count,
    'expert_max_active_reviews', v_cap
  );
END;
$$;

REVOKE ALL ON FUNCTION public.admin_assign_review_atomic(uuid, uuid, uuid, timestamptz, text) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.admin_assign_review_atomic(uuid, uuid, uuid, timestamptz, text) TO service_role;
