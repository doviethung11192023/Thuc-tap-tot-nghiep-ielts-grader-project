"use client";

import React, { useState, useEffect } from 'react';
import { Loader2 } from 'lucide-react';
import { useAuth } from '@/hooks/useAuth';
import { supabase } from '@/lib/supabase';
import { extractApiErrorMessage } from '@/lib/api-error';
import { getMyProfile, updateProfile, getLearnerGoals, updateLearnerGoals } from '@/services/users';
import { getLearningProfileOverview } from '@/services/learning-profile';
import type { AdaptiveStreakData, LearnerBadgesData } from '@/types/learning-profile';

interface AttemptRow {
  submitted_at: string | null;
  band: number | null;
  status: string | null;
}
import { toast } from "sonner";
import { BlurFadeCard } from '@/components/motion';
import { ProfileStatsSidebar, type ProfileAchievementStats } from '@/components/profile/ProfileStatsSidebar';
import { ProfileGoalsCard, type ProfileGoalsState } from '@/components/profile/ProfileGoalsCard';
import { ProfileAccountForm } from '@/components/profile/ProfileAccountForm';
import { ProfilePasswordForm } from '@/components/profile/ProfilePasswordForm';
import { deriveTargetOverall } from '@/lib/ielts-target-band';
import { useQueryClient } from '@tanstack/react-query';
import { invalidateLearningProfileCache } from '@/hooks/useLearningProfile';

const SESSION_FRESH_MS = 15 * 60 * 1000;

function formatOAuthProviderLabel(providers: string[] | null): string {
  const oauthOnly = (providers || []).filter((p) => p !== 'email');
  if (oauthOnly.length === 0) return 'mạng xã hội';
  return oauthOnly
    .map((p) => (p === 'google' ? 'Google' : p === 'facebook' ? 'Facebook' : p))
    .join(' / ');
}

function isRecentSignIn(lastSignInAt: string | null): boolean {
  if (!lastSignInAt) return false;
  const ts = Date.parse(lastSignInAt);
  return Number.isFinite(ts) && Date.now() - ts <= SESSION_FRESH_MS;
}

export default function ProfilePage() {
  const { user, loading, authProviders, hasPasswordProvider, lastSignInAt, refreshAuthSession } = useAuth();
  const queryClient = useQueryClient();
  const [newName, setNewName] = useState('');
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [isUpdatingName, setIsUpdatingName] = useState(false);
  const [isUpdatingPassword, setIsUpdatingPassword] = useState(false);
  const [requiresEmailFallback, setRequiresEmailFallback] = useState(false);
  const [sendingResetLink, setSendingResetLink] = useState(false);
  const [resetLinkSent, setResetLinkSent] = useState(false);
  const [stats, setStats] = useState<ProfileAchievementStats>({
    totalCompleted: 0,
    highestOverall: 0,
    latestSubmit: '-',
  });
  const [loadingStats, setLoadingStats] = useState(true);
  const [streak, setStreak] = useState<AdaptiveStreakData | undefined>(undefined);
  const [badges, setBadges] = useState<LearnerBadgesData | undefined>(undefined);
  const [goals, setGoals] = useState<ProfileGoalsState>({
    target_overall: 6.5,
    target_listening: 6.5,
    target_reading: 6.5,
    target_writing: 6.5,
    target_speaking: 6.5,
    test_date: '',
  });
  const [loadingGoals, setLoadingGoals] = useState(true);
  const [isSavingGoals, setIsSavingGoals] = useState(false);
  const [hasVoiceConsent, setHasVoiceConsent] = useState(false);
  const [isUpdatingConsent, setIsUpdatingConsent] = useState(false);

  useEffect(() => {
    if (!user?.id) return;
    let cancelled = false;

    const loadProfileData = async () => {
      try {
        const [meRes, goalRes, attemptsRes, overviewRes] = await Promise.all([
          getMyProfile().catch(() => null),
          getLearnerGoals().catch(() => null),
          supabase
            .from('attempt_results')
            .select('band, submitted_at, status')
            .eq('learner_id', user.id)
            .not('submitted_at', 'is', null),
          getLearningProfileOverview().catch(() => null),
        ]);
        if (cancelled) return;

        if (overviewRes) {
          setStreak(overviewRes.adaptive_streak);
          setBadges(overviewRes.badges);
        }

        setNewName(meRes?.full_name || user.full_name || '');
        setHasVoiceConsent(
          meRes ? Boolean(meRes.voice_consent_at) : Boolean(user.voice_consent_at)
        );

        if (goalRes) {
          setGoals({
            target_overall: goalRes.target_overall ?? 6.5,
            target_listening: goalRes.target_listening ?? 6.5,
            target_reading: goalRes.target_reading ?? 6.5,
            target_writing: goalRes.target_writing ?? 6.5,
            target_speaking: goalRes.target_speaking ?? 6.5,
            test_date: goalRes.test_date ?? '',
          });
        }

        const rawRows = (attemptsRes.data || []) as AttemptRow[];
        const rows = rawRows
          .map((a) => ({
            submitted_at: String(a.submitted_at || ''),
            band: Number(a.band || 0),
            status: a.status,
          }))
          .sort((a, b) => b.submitted_at.localeCompare(a.submitted_at));

        if (rows.length > 0) {
          const latestDate = new Date(rows[0].submitted_at).toLocaleDateString('vi-VN', {
            day: '2-digit',
            month: '2-digit',
            year: 'numeric',
          });
          setStats({
            totalCompleted: rows.length,
            highestOverall: Math.max(...rows.map((r) => r.band)),
            latestSubmit: latestDate,
          });
        } else {
          setStats({ totalCompleted: 0, highestOverall: 0, latestSubmit: '-' });
        }
      } finally {
        if (!cancelled) {
          setLoadingStats(false);
          setLoadingGoals(false);
        }
      }
    };

    void loadProfileData();
    return () => {
      cancelled = true;
    };
  }, [user?.id, user?.full_name, user?.voice_consent_at]);

  const handleUpdateName = async () => {
    if (!newName.trim()) return void toast.error('Vui lòng nhập họ và tên');
    setIsUpdatingName(true);
    try {
      await updateProfile({ full_name: newName.trim() });
      // Hồ sơ được cache trong bộ nhớ (60s) và localStorage: tải lại ngay để header và mọi trang hiện tên mới
      await refreshAuthSession();
      toast.success('Cập nhật tên thành công!');
    } catch (err: unknown) {
      toast.error(extractApiErrorMessage(err, 'Có lỗi xảy ra khi cập nhật tên'));
    } finally {
      setIsUpdatingName(false);
    }
  };

  const handleToggleVoiceConsent = async () => {
    setIsUpdatingConsent(true);
    try {
      const nextConsent = !hasVoiceConsent;
      await updateProfile({ voice_consent: nextConsent });
      setHasVoiceConsent(nextConsent);
      await refreshAuthSession();
      toast.success(nextConsent ? 'Đã kích hoạt đồng ý xử lý giọng nói' : 'Đã hủy đồng ý xử lý giọng nói');
    } catch {
      toast.error('Lỗi khi cập nhật trạng thái đồng ý giọng nói');
    } finally {
      setIsUpdatingConsent(false);
    }
  };

  const handleSaveGoals = async () => {
    setIsSavingGoals(true);
    try {
      const payload: Parameters<typeof updateLearnerGoals>[0] = {
        // Overall luôn suy ra từ 4 kỹ năng (backend cũng tính lại)
        target_overall: deriveTargetOverall(Number(goals.target_listening), Number(goals.target_reading), Number(goals.target_writing), Number(goals.target_speaking)),
        target_listening: Number(goals.target_listening),
        target_reading: Number(goals.target_reading),
        target_writing: Number(goals.target_writing),
        target_speaking: Number(goals.target_speaking),
      };
      if (goals.test_date) payload.test_date = goals.test_date;
      await updateLearnerGoals(payload);
      // Hồ sơ học tập, gợi ý bài và chuỗi học (đếm ngược ngày thi) đều cache phía trình duyệt: bỏ để tải bản mới
      invalidateLearningProfileCache();
      void queryClient.invalidateQueries({ queryKey: ['student-streak-summary'] });
      toast.success('Đã lưu mục tiêu IELTS thành công!');
    } catch (err: unknown) {
      toast.error(extractApiErrorMessage(err, 'Lỗi khi lưu mục tiêu IELTS'));
    } finally {
      setIsSavingGoals(false);
    }
  };

  const oauthProviderLabel = formatOAuthProviderLabel(authProviders);

  const handleSendPasswordResetLink = async () => {
    if (!user?.email || resetLinkSent) return;
    setSendingResetLink(true);
    try {
      const { error } = await supabase.auth.resetPasswordForEmail(user.email, {
        redirectTo: `${window.location.origin}/auth/callback?next=/reset-password`,
      });
      if (error) throw error;
      setResetLinkSent(true);
      toast.success(`Đã gửi liên kết đặt mật khẩu tới ${user.email}!`);
    } catch (err: unknown) {
      toast.error(extractApiErrorMessage(err, 'Không thể gửi email thiết lập mật khẩu. Vui lòng thử lại sau.'));
    } finally {
      setSendingResetLink(false);
    }
  };

  const handleUpdatePassword = async (): Promise<boolean> => {
    if (hasPasswordProvider && !currentPassword) {
      toast.error('Vui lòng nhập mật khẩu hiện tại');
      return false;
    }
    if (!newPassword || newPassword.length < 8 || newPassword.length > 128) {
      toast.error('Mật khẩu mới phải có từ 8 đến 128 ký tự');
      return false;
    }
    if (hasPasswordProvider && newPassword === currentPassword) {
      toast.error('Mật khẩu mới không được trùng với mật khẩu cũ');
      return false;
    }
    if (newPassword !== confirmPassword) {
      toast.error('Xác nhận mật khẩu không khớp');
      return false;
    }

    if (!hasPasswordProvider && !isRecentSignIn(lastSignInAt)) {
      setRequiresEmailFallback(true);
      toast.info('Phiên đăng nhập đã quá 15 phút — vui lòng xác nhận qua liên kết gửi về email của bạn.');
      return false;
    }

    setIsUpdatingPassword(true);
    try {
      if (hasPasswordProvider && user?.email) {
        const { error: verifyError } = await supabase.auth.signInWithPassword({
          email: user.email,
          password: currentPassword,
        });
        if (verifyError) {
          toast.error('Mật khẩu hiện tại không chính xác!');
          return false;
        }
      }
      const { error } = await supabase.auth.updateUser({ password: newPassword });
      if (error) {
        const msg = (error.message || '').toLowerCase();
        if (!hasPasswordProvider && (msg.includes('reauth') || msg.includes('nonce') || msg.includes('session'))) {
          setRequiresEmailFallback(true);
          toast.info('Hệ thống yêu cầu xác nhận qua email trước khi tạo mật khẩu. Vui lòng bấm gửi liên kết bên trên.');
          return false;
        }
        throw error;
      }

      if (!hasPasswordProvider) {
        await refreshAuthSession();
        setRequiresEmailFallback(false);
        toast.success(
          `Đã tạo mật khẩu! Bạn có thể đăng nhập bằng cả ${oauthProviderLabel} và Email + Mật khẩu.`
        );
      } else {
        toast.success('Đổi mật khẩu thành công!');
      }
      setCurrentPassword('');
      setNewPassword('');
      setConfirmPassword('');
      return true;
    } catch (err: unknown) {
      toast.error(extractApiErrorMessage(err, 'Có lỗi xảy ra khi cập nhật mật khẩu'));
      return false;
    } finally {
      setIsUpdatingPassword(false);
    }
  };

  if (loading) {
    return <div className="flex justify-center items-center h-64"><Loader2 className="w-8 h-8 animate-spin text-[#932120]" /></div>;
  }
  if (!user) {
    return <div className="text-center py-12"><p className="text-zinc-500">Vui lòng đăng nhập để xem thông tin</p></div>;
  }

  return (
    <div className="w-full space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-zinc-900">Hồ sơ cá nhân</h1>
        <p className="text-zinc-500 mt-1">Quản lý thông tin tài khoản, mục tiêu IELTS và xem tổng quan thành tích</p>
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <BlurFadeCard inView={false} index={0}>
          <ProfileStatsSidebar
            user={user}
            stats={stats}
            loadingStats={loadingStats}
            hasVoiceConsent={hasVoiceConsent}
            isUpdatingConsent={isUpdatingConsent}
            onToggleVoiceConsent={handleToggleVoiceConsent}
            streak={streak}
            badges={badges}
            onBadgesUpdated={setBadges}
          />
        </BlurFadeCard>
        <div className="lg:col-span-2 space-y-6">
          <BlurFadeCard inView={false} index={1}>
            <ProfileGoalsCard
              goals={goals}
              loadingGoals={loadingGoals}
              isSavingGoals={isSavingGoals}
              onChange={setGoals}
              onSubmit={handleSaveGoals}
            />
          </BlurFadeCard>
          <BlurFadeCard index={2}>
            <ProfileAccountForm
              fullName={newName}
              email={user.email || ''}
              isUpdating={isUpdatingName}
              onNameChange={setNewName}
              onSubmit={handleUpdateName}
            />
          </BlurFadeCard>
          <BlurFadeCard index={3}>
            <ProfilePasswordForm
              currentPassword={currentPassword}
              newPassword={newPassword}
              confirmPassword={confirmPassword}
              isUpdating={isUpdatingPassword}
              hasPasswordProvider={hasPasswordProvider}
              oauthProviderLabel={oauthProviderLabel}
              userEmail={user.email || ''}
              requiresEmailFallback={requiresEmailFallback}
              sendingResetLink={sendingResetLink}
              resetLinkSent={resetLinkSent}
              onCurrentChange={setCurrentPassword}
              onNewChange={setNewPassword}
              onConfirmChange={setConfirmPassword}
              onSendPasswordResetLink={handleSendPasswordResetLink}
              onSubmit={handleUpdatePassword}
            />
          </BlurFadeCard>
        </div>
      </div>
    </div>
  );
}
