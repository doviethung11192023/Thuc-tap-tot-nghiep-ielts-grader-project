"use client";

import { useEffect, useState, Suspense } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { supabase } from '@/lib/supabase';
import { Loader2 } from 'lucide-react';
import { toast } from "sonner";
import { safeInternalPath } from '@/lib/safe-redirect';

// Hai lớp chống open redirect: safeInternalPath chuẩn hoá và loại //, /\, URL tuyệt đối; sau đó chỉ cho các trang trong danh sách
const SAFE_NEXT_PREFIX_RE =
  /^\/(reset-password|learning-profile|test-practice|profile|results|dashboard|history|admin|expert)(\/|\?|$)/;

function CallbackContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const handleAuthCallback = async () => {
      try {
        const oauthError = searchParams.get('error_description') || searchParams.get('error');
        if (oauthError) {
          throw new Error(oauthError);
        }

        // getSession() trong supabase-js v2 tự chờ quá trình detectSessionInUrl/PKCE hoàn tất;
        // nếu có ?code= mà chưa có phiên hoặc là phiên recovery mới thì trao đổi mã rõ ràng để tránh race.
        let { data: { session }, error: sessionError } = await supabase.auth.getSession();
        const code = searchParams.get('code');
        const nextRaw = searchParams.get('next');
        if (code && (!session || nextRaw === '/reset-password')) {
          const { data: exchanged, error: exchangeError } = await supabase.auth.exchangeCodeForSession(code);
          if (!exchangeError && exchanged?.session) {
            session = exchanged.session;
            sessionError = null;
          } else if (!session && exchangeError) {
            sessionError = exchangeError;
          }
        }

        if (sessionError) throw sessionError;
        if (!session) throw new Error('Không tìm thấy phiên đăng nhập. Vui lòng thử lại.');

        // Lưu token cho api-client.ts sử dụng
        localStorage.setItem("supabase_access_token", session.access_token);

        // Vai trò để điều hướng (hồ sơ do trigger handle_new_user tạo khi đăng ký)
        const { data: userData } = await supabase
          .from('profiles')
          .select('role')
          .eq('id', session.user.id)
          .single();

        // Kiểm tra tham số next chuyển hướng (ví dụ: /reset-password), chống Open Redirect
        const nextParam = safeInternalPath(searchParams.get('next'), '');
        if (nextParam && SAFE_NEXT_PREFIX_RE.test(nextParam)) {
          router.push(nextParam);
          return;
        }

        // Đăng nhập thành công, điều hướng theo vai trò
        toast.success('Đăng nhập thành công!');
        if (userData?.role === 'admin') {
          router.push('/admin/statistics');
        } else if (userData?.role === 'expert') {
          router.push('/expert/profile');
        } else {
          router.push('/learning-profile');
        }
        
      } catch (err: any) {
        console.error("Auth Callback Error:", err);
        setError(err.message || 'Lỗi xác thực. Vui lòng thử lại.');
      }
    };

    handleAuthCallback();
  }, [router, searchParams]);

  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-zinc-50">
        <div className="bg-white p-8 rounded-2xl shadow-sm text-center border border-red-100 max-w-md w-full">
          <h2 className="text-xl font-bold text-red-600 mb-2">Lỗi Xác Thực</h2>
          <p className="text-zinc-600 mb-6 text-sm">{error}</p>
          <button 
            onClick={() => router.push('/login')}
            className="px-6 py-2 bg-[#932120] text-white rounded-lg hover:bg-[#7a1a19] transition-colors font-medium text-sm"
          >
            Quay lại trang Đăng nhập
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-zinc-50 font-sans">
      <Loader2 className="w-12 h-12 text-[#932120] animate-spin mb-4" />
      <h2 className="text-xl font-medium text-zinc-700">Đang hoàn tất xác thực...</h2>
      <p className="text-zinc-500 mt-2 text-sm">Vui lòng đợi trong giây lát</p>
    </div>
  );
}

export default function AuthCallbackPage() {
  return (
    <Suspense fallback={
      <div className="min-h-screen flex flex-col items-center justify-center bg-zinc-50 font-sans">
        <Loader2 className="w-12 h-12 text-[#932120] animate-spin mb-4" />
        <h2 className="text-xl font-medium text-zinc-700">Đang tải...</h2>
      </div>
    }>
      <CallbackContent />
    </Suspense>
  );
}
