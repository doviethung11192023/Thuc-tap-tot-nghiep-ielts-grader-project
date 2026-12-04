"use client";

import React, { useState } from 'react';
import Link from 'next/link';
import { CheckCircle } from 'lucide-react';
import { MoonLabLogo } from '@/components/brand/MoonLabLogo';
import { PasswordInput } from '@/components/ui/password-input';
import { supabase } from '@/lib/supabase';
import { useRouter } from 'next/navigation';
import { toast } from "sonner";

export default function RegisterPage() {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [isSuccess, setIsSuccess] = useState(false);
  const router = useRouter();

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    if (password.length < 8) {
      toast.error('Mật khẩu phải có ít nhất 8 ký tự!');
      return;
    }
    setLoading(true);
    
    try {
      const { data, error } = await supabase.auth.signUp({
        email,
        password,
        options: {
          data: {
            full_name: name,
          },
        },
      });

      if (error) {
        if (error.message.toLowerCase().includes('rate limit') || error.status === 429) {
          toast.error('Bạn đã gửi quá nhiều yêu cầu. Vui lòng thử lại sau 1 tiếng.');
        } else if (error.message.toLowerCase().includes('invalid') || error.status === 400) {
          toast.error('Email không hợp lệ. Vui lòng sử dụng email thật (VD: @gmail.com).');
        } else {
          toast.error('Đăng ký thất bại: ' + error.message);
        }
        return;
      }

      if (data.user) {
        if (data.session) {
          // Auto login if email confirmation is disabled
          toast.success('Đăng ký thành công!');
          router.push('/learning-profile');
        } else {
          // Show check email screen
          setIsSuccess(true);
        }
      }
    } catch (err) {
      console.error(err);
      toast.error('Đã có lỗi xảy ra. Vui lòng thử lại.');
    } finally {
      setLoading(false);
    }
  };

  const handleOAuthLogin = async (provider: 'google' | 'facebook') => {
    try {
      const { error } = await supabase.auth.signInWithOAuth({
        provider,
        options: {
          redirectTo: `${window.location.origin}/auth/callback`,
        },
      });
      if (error) {
        toast.error(`Đăng nhập ${provider} thất bại: ` + error.message);
      }
    } catch (err) {
      console.error(err);
      toast.error('Đã có lỗi xảy ra khi kết nối OAuth.');
    }
  };

  if (isSuccess) {
    return (
      <div className="relative min-h-screen overflow-hidden bg-[var(--ux-page)] flex flex-col justify-center py-12 px-4 sm:px-6 lg:px-8 font-sans text-[var(--ux-ink)]">
        <div className="relative z-10 sm:mx-auto sm:w-full sm:max-w-md">
          <div className="bg-[var(--ux-surface)] py-8 px-5 sm:px-10 rounded-2xl shadow-lg border border-[var(--ux-line)] text-center">
            <CheckCircle className="w-16 h-16 text-emerald-600 mx-auto mb-4" />
            <h2 className="text-2xl font-extrabold text-[var(--ux-ink)] mb-2">Đăng ký thành công!</h2>
            <p className="text-[var(--ux-ink-2)] text-sm mb-6 leading-relaxed">
              Chúng tôi đã gửi một email xác thực đến <strong>{email}</strong>. Vui lòng kiểm tra hộp thư đến (hoặc thư mục Spam) và click vào link xác thực để kích hoạt tài khoản.
            </p>
            <Link href="/login" className="w-full flex justify-center py-2.5 px-4 border border-transparent rounded-xl shadow-sm text-sm font-bold text-white bg-[#932120] hover:bg-[#7a1a19] transition-all">
              Trở về trang Đăng nhập
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="relative min-h-screen overflow-hidden bg-[var(--ux-page)] flex flex-col justify-center py-12 px-4 sm:px-6 lg:px-8 font-sans text-[var(--ux-ink)]">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -top-40 left-1/2 -translate-x-1/2 w-[720px] h-[360px] rounded-full bg-[radial-gradient(ellipse_at_center,rgba(147,33,32,0.12)_0%,rgba(217,119,6,0.06)_50%,transparent_75%)] blur-2xl"
      />
      <div className="relative z-10 sm:mx-auto sm:w-full sm:max-w-md text-center">
        <div className="flex justify-center">
          <div className="inline-flex rounded-2xl ring-4 ring-rose-100/80 shadow-lg">
            <MoonLabLogo variant="mark-only" size="lg" />
          </div>
        </div>
        <h1 className="mt-4 text-2xl font-extrabold tracking-tight text-[var(--ux-ink)]">
          Moon<span className="text-[#932120]">Lab</span> IELTS
        </h1>
        <p className="mt-1 text-xs font-medium text-[var(--ux-ink-2)]">
          Tạo tài khoản học viên để lưu lộ trình &amp; bài chấm AI/Chuyên gia
        </p>
        <div className="mt-6 flex justify-center border-b border-[var(--ux-line)]">
          <Link href="/login" className="px-8 py-3 text-sm font-bold text-[var(--ux-ink-2)] hover:text-[var(--ux-ink)] transition-colors">
            Đăng nhập
          </Link>
          <Link href="/register" className="px-8 py-3 text-sm font-bold text-[#932120] border-b-2 border-[#932120]">
            Đăng ký
          </Link>
        </div>
      </div>

      <div className="relative z-10 mt-6 sm:mx-auto sm:w-full sm:max-w-md">
        <div className="bg-[var(--ux-surface)] py-8 px-5 sm:px-10 rounded-2xl shadow-lg border border-[var(--ux-line)]">
          <form className="space-y-5" action="#" method="POST" onSubmit={handleRegister}>
            <div>
              <label htmlFor="name" className="block text-sm font-semibold text-[var(--ux-ink)]">
                Họ và tên
              </label>
              <div className="mt-1">
                <input
                  id="name"
                  name="name"
                  type="text"
                  autoComplete="name"
                  placeholder="Nguyễn Văn A"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="appearance-none block w-full px-3.5 py-2.5 border border-[var(--ux-line-2)] rounded-xl shadow-2xs placeholder:text-[var(--ux-ink-3)] focus:outline-none focus:ring-2 focus:ring-[#932120]/25 focus:border-[#932120] sm:text-sm transition-colors"
                />
              </div>
            </div>

            <div>
              <label htmlFor="email" className="block text-sm font-semibold text-[var(--ux-ink)]">
                Địa chỉ email
              </label>
              <div className="mt-1">
                <input
                  id="email"
                  name="email"
                  type="email"
                  autoComplete="email"
                  placeholder="email@gmail.com"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="appearance-none block w-full px-3.5 py-2.5 border border-[var(--ux-line-2)] rounded-xl shadow-2xs placeholder:text-[var(--ux-ink-3)] focus:outline-none focus:ring-2 focus:ring-[#932120]/25 focus:border-[#932120] sm:text-sm transition-colors"
                />
              </div>
            </div>

            <div>
              <label htmlFor="password" className="block text-sm font-semibold text-[var(--ux-ink)]">
                Mật khẩu
              </label>
              <div className="mt-1">
                <PasswordInput
                  id="password"
                  name="password"
                  autoComplete="new-password"
                  placeholder="Tối thiểu 8 ký tự"
                  minLength={8}
                  maxLength={128}
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="appearance-none block w-full pl-3.5 py-2.5 border border-[var(--ux-line-2)] rounded-xl shadow-2xs placeholder:text-[var(--ux-ink-3)] focus:outline-none focus:ring-2 focus:ring-[#932120]/25 focus:border-[#932120] sm:text-sm transition-colors"
                />
              </div>
            </div>

            <div>
              <button
                type="submit"
                disabled={loading}
                className="w-full min-h-[42px] flex justify-center items-center py-2.5 px-4 border border-transparent rounded-xl shadow-sm text-sm font-bold text-white bg-[#932120] hover:bg-[#7a1a19] transition-all disabled:opacity-50 cursor-pointer"
              >
                {loading ? 'Đang đăng ký...' : 'Đăng ký tài khoản'}
              </button>
            </div>
          </form>

          <div className="mt-6">
            <div className="relative">
              <div className="absolute inset-0 flex items-center">
                <div className="w-full border-t border-zinc-300" />
              </div>
              <div className="relative flex justify-center text-sm">
                <span className="px-2 bg-white text-zinc-500">Hoặc tiếp tục với</span>
              </div>
            </div>

            <div className="mt-6 grid grid-cols-2 gap-3">
              <button
                type="button"
                onClick={() => handleOAuthLogin('google')}
                className="w-full flex justify-center items-center py-2.5 px-4 border border-zinc-300 rounded-lg shadow-sm bg-white text-sm font-medium text-zinc-700 hover:bg-zinc-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-[#932120]"
              >
                <svg className="w-5 h-5 mr-2" viewBox="0 0 24 24">
                  <path d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" fill="#4285F4" />
                  <path d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" fill="#34A853" />
                  <path d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z" fill="#FBBC05" />
                  <path d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" fill="#EA4335" />
                </svg>
                Google
              </button>
              <button
                type="button"
                onClick={() => handleOAuthLogin('facebook')}
                className="w-full flex justify-center items-center py-2.5 px-4 border border-transparent rounded-lg shadow-sm bg-[#1877F2] text-sm font-medium text-white hover:bg-[#166FE5] focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-[#1877F2]"
              >
                <svg className="w-5 h-5 mr-2" fill="currentColor" viewBox="0 0 24 24">
                  <path d="M24 12.073c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.99 4.388 10.954 10.125 11.854v-8.385H7.078v-3.469h3.047V9.43c0-3.007 1.792-4.669 4.533-4.669 1.312 0 2.686.235 2.686.235v2.953H15.83c-1.491 0-1.956.925-1.956 1.874v2.25h3.328l-.532 3.469h-2.796v8.385C19.612 23.027 24 18.062 24 12.073z"/>
                </svg>
                Facebook
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
