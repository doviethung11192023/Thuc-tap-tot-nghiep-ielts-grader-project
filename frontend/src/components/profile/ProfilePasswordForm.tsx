"use client";

import React, { useState } from 'react';
import { Info, Loader2, Lock, MailCheck, Send, ShieldAlert } from 'lucide-react';
import { PasswordInput } from '@/components/ui/password-input';

interface ProfilePasswordFormProps {
  currentPassword: string;
  newPassword: string;
  confirmPassword: string;
  isUpdating: boolean;
  hasPasswordProvider?: boolean;
  oauthProviderLabel?: string;
  userEmail?: string;
  requiresEmailFallback?: boolean;
  sendingResetLink?: boolean;
  resetLinkSent?: boolean;
  onCurrentChange: (v: string) => void;
  onNewChange: (v: string) => void;
  onConfirmChange: (v: string) => void;
  onSendPasswordResetLink?: () => Promise<void> | void;
  onSubmit: () => Promise<boolean> | void;
}

export function ProfilePasswordForm({
  currentPassword,
  newPassword,
  confirmPassword,
  isUpdating,
  hasPasswordProvider = true,
  oauthProviderLabel = 'Google',
  userEmail = '',
  requiresEmailFallback = false,
  sendingResetLink = false,
  resetLinkSent = false,
  onCurrentChange,
  onNewChange,
  onConfirmChange,
  onSendPasswordResetLink,
  onSubmit,
}: ProfilePasswordFormProps) {
  const [showCurrent, setShowCurrent] = useState(false);
  const [showNew, setShowNew] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const ok = await onSubmit();
    if (ok) {
      setShowCurrent(false);
      setShowNew(false);
      setShowConfirm(false);
    }
  };

  const mismatch = confirmPassword.length > 0 && newPassword !== confirmPassword;

  return (
    <div className="bg-white rounded-xl border border-zinc-200 shadow-sm overflow-hidden">
      <div className="p-4 border-b border-zinc-200 bg-zinc-50 flex items-center justify-between gap-2">
        <h3 className="font-bold text-zinc-800 text-sm">
          {hasPasswordProvider ? 'Đổi mật khẩu' : 'Thiết lập mật khẩu đăng nhập'}
        </h3>
        {!hasPasswordProvider && (
          <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-sky-50 text-sky-800 border border-sky-200">
            Liên kết {oauthProviderLabel}
          </span>
        )}
      </div>

      <form onSubmit={handleSubmit} className="p-6 space-y-5">
        {!hasPasswordProvider && (
          <>
            <input
              type="text"
              autoComplete="username"
              value={userEmail}
              readOnly
              tabIndex={-1}
              aria-hidden="true"
              className="sr-only"
            />
            <div className="rounded-xl border border-sky-200 bg-sky-50/70 px-4 py-3 text-xs text-sky-950 flex items-start gap-2.5 leading-relaxed">
              <Info className="w-4 h-4 text-sky-700 shrink-0 mt-0.5" />
              <p>
                Tài khoản này đang đăng nhập qua <strong>{oauthProviderLabel}</strong> và chưa có mật khẩu riêng.
                Bạn có thể tạo mật khẩu bên dưới để đăng nhập bằng cả Email + Mật khẩu mà vẫn giữ nguyên liên kết{' '}
                <strong>{oauthProviderLabel}</strong>.
              </p>
            </div>
          </>
        )}

        {!hasPasswordProvider && requiresEmailFallback && onSendPasswordResetLink && (
          <div className="rounded-xl border border-amber-300 bg-amber-50/80 p-4 space-y-2.5 text-xs text-amber-950">
            <div className="flex items-start gap-2">
              <ShieldAlert className="w-4 h-4 text-amber-700 shrink-0 mt-0.5" />
              <p className="leading-relaxed">
                Để bảo vệ tài khoản khi phiên đăng nhập đã lâu hoặc bật xác thực lại, vui lòng nhận liên kết thiết lập
                mật khẩu gửi về email <strong>{userEmail}</strong>.
              </p>
            </div>
            {resetLinkSent ? (
              <p className="inline-flex items-center gap-1.5 font-bold text-emerald-800 bg-emerald-50 border border-emerald-200 rounded-lg px-3 py-1.5">
                <MailCheck className="w-4 h-4 shrink-0" />
                Đã gửi liên kết đặt mật khẩu tới {userEmail}. Kiểm tra hộp thư để tiếp tục!
              </p>
            ) : (
              <button
                type="button"
                disabled={sendingResetLink}
                onClick={() => void onSendPasswordResetLink()}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-[#932120] hover:bg-[#7a1a19] text-white font-bold text-xs transition-colors disabled:opacity-50 cursor-pointer"
              >
                {sendingResetLink ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Send className="w-3.5 h-3.5" />}
                <span>Gửi liên kết đặt mật khẩu tới {userEmail}</span>
              </button>
            )}
          </div>
        )}

        {hasPasswordProvider && (
          <div>
            <label htmlFor="profile-current-password" className="block text-sm font-medium text-zinc-700 mb-1">
              Mật khẩu hiện tại
            </label>
            <PasswordInput
              id="profile-current-password"
              name="current_password"
              autoComplete="current-password"
              placeholder="••••••••"
              leftIcon={<Lock className="w-5 h-5" />}
              showLabel="Hiện mật khẩu hiện tại"
              hideLabel="Ẩn mật khẩu hiện tại"
              visible={showCurrent}
              onVisibleChange={setShowCurrent}
              value={currentPassword}
              onChange={(e) => onCurrentChange(e.target.value)}
              className="w-full py-2 border border-zinc-300 rounded-lg text-sm focus:outline-none focus:border-[#932120] focus:ring-1 focus:ring-[#932120] transition-colors"
            />
          </div>
        )}

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-5">
          <div>
            <label htmlFor="profile-new-password" className="block text-sm font-medium text-zinc-700 mb-1">
              Mật khẩu mới
            </label>
            <PasswordInput
              id="profile-new-password"
              name="new_password"
              autoComplete="new-password"
              placeholder="Tối thiểu 8 ký tự"
              minLength={8}
              maxLength={128}
              leftIcon={<Lock className="w-5 h-5" />}
              showLabel="Hiện mật khẩu mới"
              hideLabel="Ẩn mật khẩu mới"
              visible={showNew}
              onVisibleChange={setShowNew}
              value={newPassword}
              onChange={(e) => onNewChange(e.target.value)}
              className="w-full py-2 border border-zinc-300 rounded-lg text-sm focus:outline-none focus:border-[#932120] focus:ring-1 focus:ring-[#932120] transition-colors"
            />
            <p className="mt-1 text-[11px] text-zinc-500">Tối thiểu 8 ký tự.</p>
          </div>
          <div>
            <label htmlFor="profile-confirm-password" className="block text-sm font-medium text-zinc-700 mb-1">
              Xác nhận mật khẩu
            </label>
            <PasswordInput
              id="profile-confirm-password"
              name="confirm_password"
              autoComplete="new-password"
              placeholder="Nhập lại mật khẩu mới"
              minLength={8}
              maxLength={128}
              leftIcon={<Lock className="w-5 h-5" />}
              showLabel="Hiện xác nhận mật khẩu"
              hideLabel="Ẩn xác nhận mật khẩu"
              visible={showConfirm}
              onVisibleChange={setShowConfirm}
              value={confirmPassword}
              onChange={(e) => onConfirmChange(e.target.value)}
              className="w-full py-2 border border-zinc-300 rounded-lg text-sm focus:outline-none focus:border-[#932120] focus:ring-1 focus:ring-[#932120] transition-colors"
            />
            {mismatch && (
              <p className="mt-1 text-[11px] font-medium text-red-600">
                Xác nhận mật khẩu chưa khớp.
              </p>
            )}
          </div>
        </div>

        <div className="pt-2">
          <button
            type="submit"
            disabled={isUpdating}
            className="border-2 border-zinc-200 text-zinc-700 px-5 py-2 rounded-lg font-bold hover:bg-zinc-50 hover:border-zinc-300 transition-colors text-sm disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2 cursor-pointer"
          >
            {isUpdating ? <Loader2 className="w-4 h-4 animate-spin" /> : null}
            <span>{hasPasswordProvider ? 'Cập nhật mật khẩu' : 'Tạo mật khẩu đăng nhập'}</span>
          </button>
        </div>
      </form>
    </div>
  );
}
