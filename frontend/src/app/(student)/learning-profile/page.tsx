"use client";

import React, { Suspense, useEffect, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { useAuth } from '@/hooks/useAuth';
import { useLearningProfile } from '@/hooks/useLearningProfile';
import { OverviewTab } from '@/components/learning-profile/OverviewTab';
import { TestPracticeTab } from '@/components/learning-profile/TestPracticeTab';
import { GoalSetterModal } from '@/components/learning-profile/GoalSetterModal';
import { AlertTriangle, Target, TrendingUp, RefreshCw } from 'lucide-react';

function LearningProfileTabQuerySync({
  onSync,
}: {
  onSync: (tab: 'overview' | 'test-practice') => void;
}) {
  const searchParams = useSearchParams();
  const qTab = searchParams.get('tab');
  useEffect(() => {
    if (qTab === 'overview' || qTab === 'test-practice') {
      onSync(qTab);
    }
  }, [qTab, onSync]);
  return null;
}

export default function LearningProfilePage() {
  const { user } = useAuth();
  const router = useRouter();
  const [activeTab, setActiveTab] = useState<'overview' | 'test-practice'>('overview');
  const [isGoalModalOpen, setIsGoalModalOpen] = useState(false);

  const handleTabChange = (tab: 'overview' | 'test-practice') => {
    setActiveTab(tab);
    router.replace(`/learning-profile?tab=${tab}`, { scroll: false });
  };

  const { overview, practice, loading, savingGoal, error, saveGoals, refresh } = useLearningProfile();

  return (
    <div className="w-full space-y-6">
      <Suspense fallback={null}>
        <LearningProfileTabQuerySync onSync={setActiveTab} />
      </Suspense>
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center border-b border-zinc-200 pb-4 gap-3">
        <div>
          <h1 className="text-2xl font-black text-zinc-900 tracking-tight">Hồ Sơ Năng Lực Học Tập (Learning Profile)</h1>
          <p className="text-xs sm:text-sm text-zinc-500 mt-1">Theo dõi tiến độ, tần suất học và sự cải thiện điểm số thực tế sau mỗi bài thi.</p>
        </div>
        <button
          onClick={refresh}
          disabled={loading}
          className="px-3.5 py-1.5 rounded-xl border border-zinc-200 bg-white hover:bg-zinc-50 text-xs font-bold text-zinc-700 flex items-center gap-1.5 shadow-2xs transition-colors cursor-pointer"
          title="Tải lại số liệu mới nhất"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin text-[#932120]' : 'text-zinc-500'}`} />
          <span>Làm mới</span>
        </button>
      </div>

      {error && (
        <div
          role="alert"
          className="rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 text-xs sm:text-sm text-amber-950 flex flex-wrap items-center justify-between gap-3 shadow-2xs"
        >
          <div className="flex items-start gap-2.5">
            <AlertTriangle className="w-4 h-4 text-amber-700 shrink-0 mt-0.5" />
            <div>
              <p className="font-bold">Không thể làm mới dữ liệu</p>
              <p className="text-xs text-amber-900/90 mt-0.5">{error}</p>
            </div>
          </div>
          <button
            type="button"
            onClick={refresh}
            disabled={loading}
            className="px-3 py-1.5 rounded-lg bg-[#932120] hover:bg-[#7a1a19] disabled:opacity-60 text-white text-xs font-bold transition-colors cursor-pointer shrink-0"
          >
            Thử lại
          </button>
        </div>
      )}
      
      <div className="flex space-x-1.5 bg-zinc-100 p-1 rounded-xl w-fit border border-zinc-200">
        <button 
          onClick={() => handleTabChange('overview')}
          className={`px-4 py-2 rounded-lg text-xs sm:text-sm font-bold transition-all flex items-center gap-2 cursor-pointer ${
            activeTab === 'overview' ? 'bg-white text-[#932120] shadow-xs' : 'text-zinc-600 hover:text-zinc-900'
          }`}
        >
          <Target className="w-4 h-4" />
          Tổng quan năng lực
        </button>
        <button 
          onClick={() => handleTabChange('test-practice')}
          className={`px-4 py-2 rounded-lg text-xs sm:text-sm font-bold transition-all flex items-center gap-2 cursor-pointer ${
            activeTab === 'test-practice' ? 'bg-white text-[#932120] shadow-xs' : 'text-zinc-600 hover:text-zinc-900'
          }`}
        >
          <TrendingUp className="w-4 h-4" />
          Tiến trình Test Practice
        </button>
      </div>

      {activeTab === 'overview' && (
        <OverviewTab
          userId={user?.id}
          userName={user?.full_name || 'Học viên'}
          data={overview}
          loading={loading}
          onOpenGoalModal={() => setIsGoalModalOpen(true)}
          onRefresh={refresh}
        />
      )}

      {activeTab === 'test-practice' && (
        <TestPracticeTab
          data={practice}
          loading={loading}
        />
      )}

      {isGoalModalOpen && overview && (
        <GoalSetterModal
          isOpen={isGoalModalOpen}
          onClose={() => setIsGoalModalOpen(false)}
          currentGoals={overview.goals}
          onSave={saveGoals}
          saving={savingGoal}
        />
      )}
    </div>
  );
}
