"use client";

import { useEffect, useState } from "react";
import type { User as SupabaseUser } from "@supabase/supabase-js";
import { setCurrentAccount } from "@/lib/account-scoped-cache";
import { supabase } from "@/lib/supabase";
import { useSiteGuideStore } from "@/stores/site-guide-store";
import type { User } from "@/types";

// ============================================================
// HOOK: useAuth
// Quản lý trạng thái đăng nhập toàn ứng dụng (kèm module cache tránh fetch 3x)
// ============================================================

const PROFILE_CACHE_TTL_MS = 60_000;

let cachedAuthUser: User | null = null;
let cachedProfileFetchedAt = 0;
let cachedAuthProviders: string[] | null = null;
let cachedLastSignInAt: string | null = null;
let authResolved = false;
let initPromise: Promise<User | null> | null = null;
const profileFetchMap = new Map<string, Promise<User | null>>();
let authListenerBound = false;
const subscribers = new Set<() => void>();

function extractProviders(authUser?: SupabaseUser | null): string[] | null {
  if (!authUser) return null;
  const raw = authUser.app_metadata?.providers;
  if (Array.isArray(raw) && raw.length > 0) {
    return raw.filter((p): p is string => typeof p === "string");
  }
  const single = authUser.app_metadata?.provider;
  if (typeof single === "string" && single) return [single];
  const fromIdentities = authUser.identities
    ?.map((item) => item.provider)
    .filter((p): p is string => Boolean(p));
  return fromIdentities && fromIdentities.length > 0 ? fromIdentities : null;
}

function syncSessionMeta(authUser?: SupabaseUser | null) {
  cachedAuthProviders = extractProviders(authUser);
  cachedLastSignInAt = authUser?.last_sign_in_at ?? null;
}

// Object hồ sơ đã phát cho component lần gần nhất (để giữ nguyên tham chiếu khi làm mới ra cùng nội dung)
let publishedUser: User | null = null;

function notifySubscribers() {
  publishedUser = cachedAuthUser;
  subscribers.forEach((cb) => cb());
}

// Hồ sơ lần trước lưu ở localStorage: reload trang hiển thị ngay, không chờ truy vấn profiles (~200–400 ms tới
// Supabase) rồi làm mới ngầm. Chỉ dùng cho giao diện; quyền thật do Core API và RLS kiểm.
const PROFILE_CACHE_KEY = "moonlab_profile_cache";

interface StoredProfileCache {
  user: User;
  fetchedAt: number;
}

function readCachedProfile(userId: string): StoredProfileCache | null {
  try {
    const raw = localStorage.getItem(PROFILE_CACHE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as StoredProfileCache | User;
    if ("user" in parsed && parsed.user?.id === userId) {
      return {
        user: parsed.user,
        fetchedAt: typeof parsed.fetchedAt === "number" ? parsed.fetchedAt : 0,
      };
    }
    if ("id" in parsed && parsed.id === userId) {
      return { user: parsed, fetchedAt: 0 };
    }
    return null;
  } catch {
    return null;
  }
}

function writeCachedProfile(user: User | null) {
  try {
    if (user) {
      localStorage.setItem(
        PROFILE_CACHE_KEY,
        JSON.stringify({ user, fetchedAt: Date.now() })
      );
    } else {
      localStorage.removeItem(PROFILE_CACHE_KEY);
    }
  } catch {
    // localStorage đầy hoặc bị chặn: bỏ qua, lần sau lại chờ truy vấn như cũ
  }
}

async function fetchUserProfileOnce(userId: string, authUser?: SupabaseUser | null, force = false): Promise<User | null> {
  if (!force && cachedAuthUser && cachedAuthUser.id === userId && Date.now() - cachedProfileFetchedAt < PROFILE_CACHE_TTL_MS) {
    return cachedAuthUser;
  }
  const existing = profileFetchMap.get(userId);
  if (existing) return existing;

  const task = (async () => {
    try {
      const { data } = await supabase
        .from("profiles")
        .select("id, email, full_name, role, avatar_key, is_active, created_at")
        .eq("id", userId)
        .single();
      if (data) {
        let voiceConsentAt: string | null = null;
        if (data.role === "learner") {
          const { data: lp } = await supabase
            .from("learner_profiles")
            .select("voice_consent_at")
            .eq("user_id", userId)
            .maybeSingle();
          voiceConsentAt = lp?.voice_consent_at ?? null;
        }
        cachedAuthUser = {
          ...data,
          avatar_url: data.avatar_key ?? null,
          voice_consent_at: voiceConsentAt,
          updated_at: data.created_at,
        } as User;
      } else if (authUser) {
        cachedAuthUser = {
          id: authUser.id,
          email: authUser.email,
          full_name: authUser.user_metadata?.full_name || authUser.email?.split("@")[0] || "User",
          role: authUser.app_metadata?.role || "learner",
          is_active: true,
          created_at: authUser.created_at || new Date().toISOString(),
          updated_at: new Date().toISOString(),
        } as User;
      } else {
        cachedAuthUser = null;
      }
    } catch (err) {
      console.error("fetchUserProfile error:", err);
      if (authUser) {
        cachedAuthUser = {
          id: authUser.id,
          email: authUser.email,
          full_name: authUser.user_metadata?.full_name || authUser.email?.split("@")[0] || "User",
          role: authUser.app_metadata?.role || "learner",
          is_active: true,
          created_at: authUser.created_at || new Date().toISOString(),
          updated_at: new Date().toISOString(),
        } as User;
      } else {
        cachedAuthUser = null;
      }
    } finally {
      // Làm mới ngầm ra đúng hồ sơ cũ thì giữ nguyên object: trang dùng `user` làm dependency không tải lại lần hai
      // (bỏ updated_at vì nhánh dự phòng đặt nó theo giờ hiện tại)
      const sameAsBefore = (u: User | null) => JSON.stringify({ ...u, updated_at: undefined });
      if (publishedUser && cachedAuthUser && sameAsBefore(publishedUser) === sameAsBefore(cachedAuthUser)) {
        cachedAuthUser = publishedUser;
      }
      if (cachedAuthUser) {
        cachedProfileFetchedAt = Date.now();
      }
      writeCachedProfile(cachedAuthUser);
      authResolved = true;
      profileFetchMap.delete(userId);
      notifySubscribers();
    }
    return cachedAuthUser;
  })();

  profileFetchMap.set(userId, task);
  return task;
}

function ensureAuthInitialized() {
  if (!authListenerBound && typeof window !== "undefined") {
    authListenerBound = true;
    supabase.auth.onAuthStateChange((event, session) => {
      if (session?.user) {
        localStorage.setItem("supabase_access_token", session.access_token);
        setCurrentAccount(session.user.id); // sau khi lưu token, để dữ liệu tải lại dùng phiên mới
        syncSessionMeta(session.user);
        notifySubscribers();
        void fetchUserProfileOnce(
          session.user.id,
          session.user,
          event === "USER_UPDATED" || (event === "SIGNED_IN" && cachedAuthUser?.id !== session.user.id)
        );
      } else {
        setCurrentAccount(null);
        cachedAuthUser = null;
        cachedProfileFetchedAt = 0;
        syncSessionMeta(null);
        authResolved = true;
        localStorage.removeItem("supabase_access_token");
        writeCachedProfile(null);
        notifySubscribers();
      }
    });
  }

  if (!initPromise && !authResolved) {
    initPromise = supabase.auth
      .getSession()
      .then(async ({ data: { session } }) => {
        setCurrentAccount(session?.user?.id ?? null);
        if (session?.user) {
          localStorage.setItem("supabase_access_token", session.access_token);
          syncSessionMeta(session.user);
          const remembered = readCachedProfile(session.user.id);
          if (remembered) {
            // Mở trang ngay bằng hồ sơ đã nhớ, chỉ làm mới ngầm nếu cache quá TTL
            cachedAuthUser = remembered.user;
            cachedProfileFetchedAt = remembered.fetchedAt;
            authResolved = true;
            notifySubscribers();
            if (Date.now() - remembered.fetchedAt >= PROFILE_CACHE_TTL_MS) {
              return fetchUserProfileOnce(session.user.id, session.user, true);
            }
            return cachedAuthUser;
          }
          return fetchUserProfileOnce(session.user.id, session.user);
        }
        writeCachedProfile(null);
        cachedAuthUser = null;
        syncSessionMeta(null);
        authResolved = true;
        notifySubscribers();
        return null;
      })
      .finally(() => {
        initPromise = null;
      });
  }
}

export async function refreshAuthSession(): Promise<void> {
  const { data, error } = await supabase.auth.getUser();
  if (!error && data?.user) {
    syncSessionMeta(data.user);
    await fetchUserProfileOnce(data.user.id, data.user, true);
  }
}

export function useAuth() {
  const [user, setUser] = useState<User | null>(() => cachedAuthUser);
  const [authProviders, setAuthProviders] = useState<string[] | null>(() => cachedAuthProviders);
  const [lastSignInAt, setLastSignInAt] = useState<string | null>(() => cachedLastSignInAt);
  const [loading, setLoading] = useState<boolean>(() => !authResolved);

  useEffect(() => {
    const sync = () => {
      setUser(cachedAuthUser);
      setAuthProviders(cachedAuthProviders);
      setLastSignInAt(cachedLastSignInAt);
      setLoading(!authResolved);
    };
    subscribers.add(sync);
    ensureAuthInitialized();
    sync();

    return () => {
      subscribers.delete(sync);
    };
  }, []);

  async function signOut() {
    await supabase.auth.signOut();
    setCurrentAccount(null);
    cachedAuthUser = null;
    cachedProfileFetchedAt = 0;
    syncSessionMeta(null);
    authResolved = true;
    localStorage.removeItem("supabase_access_token");
    writeCachedProfile(null);
    useSiteGuideStore.getState().clearOnSignOut();
    notifySubscribers();
  }

  const hasPasswordProvider = authProviders === null ? true : authProviders.includes("email");

  return {
    user,
    loading,
    signOut,
    authProviders,
    hasPasswordProvider,
    lastSignInAt,
    refreshAuthSession,
  };
}
