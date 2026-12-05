"use client";

import React, { useState } from 'react';
import Link from 'next/link';
import { MailCheck } from 'lucide-react';
import { MoonLabLogo } from '@/components/brand/MoonLabLogo';
import { supabase } from '@/lib/supabase';
import { toast } from "sonner";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState('');
  const [loading, setLoading] = useState(false);
  const [isSuccess, setIsSuccess] = useState(false);

  const handleReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    
    try {
      const { error } = await supabase.auth.resetPasswordForEmail(email, {
        redirectTo: `${window.location.origin}/auth/callback?next=/reset-password`,
      });

      if (error) {
        if (error.message.toLowerCase().includes('rate limit') || error.status === 429) {
          toast.error('Bạn đã gửi quá nhiều yêu cầu. Vui lòng thử lại sau 1 tiếng.');
        } else {
          toast.error('Gửi email khôi phục thất bại: ' + error.message);
        }
      } else {
        toast.success('Email khôi phục mật khẩu đã được gửi!');
        setIsSuccess(true);
      }
    } catch (err) {
      console.error(err);
      toast.error('Đã có lỗi xảy ra. Vui lòng thử lại.');
    } finally {
      setLoading(false);
    }
  };

  if (isSuccess) {
    return (
      <div className="min-h-screen bg-[var(--ux-page)] flex flex-col justify-center py-12 px-4 sm:px-6 lg:px-8 font-sans text-[var(--ux-ink)]">
        <div className="mx-auto w-full max-w-md">
          <div className="bg-[var(--ux-surface)] py-8 px-5 sm:px-10 rounded-2xl shadow-lg border border-[var(--ux-line)] text-center">
            <MailCheck className="w-16 h-16 text-[#932120] mx-auto mb-4" />
            <h2 className="text-2xl font-bold text-zinc-900 mb-2">Đã gửi email khôi phục!</h2>
            <p className="text-zinc-600 mb-6">
              Chúng tôi đã gửi hướng dẫn đặt lại mật khẩu đến <strong>{email}</strong>. Vui lòng kiểm tra hộp thư đến hoặc thư mục Spam.
            </p>
            <Link href="/login" className="w-full flex justify-center py-2.5 px-4 border border-transparent rounded-lg shadow-sm text-sm font-bold text-white bg-[#932120] hover:bg-[#7a1a19] focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-[#932120] transition-all">
              Trở về trang Đăng nhập
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[var(--ux-page)] flex flex-col justify-center py-12 px-4 sm:px-6 lg:px-8 font-sans text-[var(--ux-ink)]">
      <div className="mx-auto w-full max-w-md">
        <div className="flex justify-center">
          <div className="inline-flex rounded-2xl ring-4 ring-rose-100/80 shadow-lg">
            <MoonLabLogo variant="mark-only" size="lg" />
          </div>
        </div>
        <h2 className="mt-6 text-center text-3xl font-extrabold text-zinc-900">
          Khôi phục mật khẩu
        </h2>
      </div>

      <div className="mt-8 mx-auto w-full max-w-md">
        <div className="bg-[var(--ux-surface)] py-8 px-5 sm:px-10 rounded-2xl shadow-lg border border-[var(--ux-line)]">
          <form className="space-y-6" action="#" method="POST" onSubmit={handleReset}>
            <div>
              <label htmlFor="email" className="block text-sm font-medium text-zinc-700">
                Địa chỉ email
              </label>
              <div className="mt-1">
                <input
                  id="email"
                  name="email"
                  type="email"
                  autoComplete="email"
                  placeholder="ban@example.com"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="appearance-none block w-full px-3 py-2 border border-zinc-300 rounded-lg shadow-sm placeholder-zinc-400 focus:outline-none focus:ring-[#932120] focus:border-[#932120] sm:text-sm transition-colors"
                />
              </div>
            </div>

            <div>
              <button
                type="submit"
                disabled={loading}
                className="w-full flex justify-center py-2.5 px-4 border border-transparent rounded-lg shadow-sm text-sm font-bold text-white bg-[#932120] hover:bg-[#7a1a19] focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-[#932120] transition-all disabled:opacity-50"
              >
                {loading ? 'Đang gửi...' : 'Gửi email khôi phục'}
              </button>
            </div>
            
            <div className="text-sm text-center">
              <Link href="/login" className="font-medium text-[#932120] hover:text-[#7a1a19]">
                Quay lại đăng nhập
              </Link>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
}
