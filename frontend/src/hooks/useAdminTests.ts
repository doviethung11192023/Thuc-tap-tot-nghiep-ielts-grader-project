import { useState, useEffect, useCallback, useTransition, useRef } from "react";
import {
  getTests,
  getTestSets,
  updateTestStatus,
  updateTestMetadata,
  bulkUpdateTestStatus,
  deleteTest,
} from "@/services/admin-content";
import type { TestItem, TestSet, SkillType, ContentStatus, AllowedMode, TestDifficulty } from "@/types/exam";
import { toast } from "sonner";
import { apiErrorDetail } from "@/lib/attempt-submission";

interface CacheEntry {
  items: TestItem[];
  total: number;
}
const testsCacheMap = new Map<string, CacheEntry>();

export function useAdminTests(testFormat: "full" | "exercise" = "full") {
  const [page, setPage] = useState(1);
  const [limit] = useState(10);
  const [skill, setSkill] = useState<SkillType | undefined>(undefined);
  const [status, setStatus] = useState<ContentStatus | undefined>(undefined);
  const [testSetId, setTestSetId] = useState<string | undefined>(undefined);
  const [difficulty, setDifficulty] = useState<string | undefined>(undefined);
  const [isPlacement, setIsPlacement] = useState<boolean | undefined>(undefined);
  const [allowedMode, setAllowedMode] = useState<AllowedMode | undefined>(undefined);
  const [sortBy, setSortBy] = useState<string>("newest");
  const [search, setSearch] = useState("");

  const [testSets, setTestSets] = useState<TestSet[]>([]);
  const [selectedIds, setSelectedIds] = useState<string[]>([]);

  const cacheKey = `${testFormat}_${page}_${limit}_${skill || ""}_${status || ""}_${testSetId || ""}_${difficulty || ""}_${isPlacement ?? ""}_${allowedMode || ""}_${sortBy}_${search.trim()}`;
  const initialCached = testsCacheMap.get(cacheKey);

  const [tests, setTests] = useState<TestItem[]>(() => initialCached?.items || []);
  const [total, setTotal] = useState<number>(() => initialCached?.total || 0);
  const [loading, setLoading] = useState<boolean>(() => !initialCached);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [isPendingTransition, startTransition] = useTransition();
  const requestSeqRef = useRef(0);

  useEffect(() => {
    getTestSets().then(setTestSets).catch(() => {});
  }, []);

  const fetchTests = useCallback(
    async (isSilent = false) => {
      const seq = ++requestSeqRef.current;
      const key = `${testFormat}_${page}_${limit}_${skill || ""}_${status || ""}_${testSetId || ""}_${difficulty || ""}_${isPlacement ?? ""}_${allowedMode || ""}_${sortBy}_${search.trim()}`;
      if (!testsCacheMap.has(key) && !isSilent) setLoading(true);
      else setIsRefreshing(true);

      try {
        const data = await getTests({
          page, limit, skill, status, test_set_id: testSetId, difficulty, is_placement: isPlacement, allowed_mode: allowedMode, sort_by: sortBy, search: search.trim() || undefined,
          test_format: testFormat
        });
        testsCacheMap.set(key, { items: data.items, total: data.total });
        if (seq === requestSeqRef.current) {
          setTests(data.items);
          setTotal(data.total);
        }
      } catch (err) {
        console.error("Failed to fetch tests:", err);
      } finally {
        if (seq === requestSeqRef.current) {
          setLoading(false);
          setIsRefreshing(false);
        }
      }
    },
    [testFormat, page, limit, skill, status, testSetId, difficulty, isPlacement, allowedMode, sortBy, search]
  );


  useEffect(() => {
    const key = `${testFormat}_${page}_${limit}_${skill || ""}_${status || ""}_${testSetId || ""}_${difficulty || ""}_${isPlacement ?? ""}_${allowedMode || ""}_${sortBy}_${search.trim()}`;
    const cached = testsCacheMap.get(key);
    if (cached) {
      setTests(cached.items);
      setTotal(cached.total);
      fetchTests(true);
    } else {
      setTests([]);
      fetchTests(false);
    }
  }, [fetchTests, testFormat, page, limit, skill, status, testSetId, difficulty, isPlacement, allowedMode, sortBy, search]);


  const handleTabClick = (newSkill: SkillType | undefined) => {
    startTransition(() => {
      setSkill(newSkill);
      setPage(1);
      setSelectedIds([]);
    });
  };

  const handleStatusChange = async (testId: string, newStatus: ContentStatus) => {
    try {
      await updateTestStatus(testId, newStatus);
      toast.success("Cập nhật trạng thái thành công");
      testsCacheMap.clear();
      fetchTests(true);
    } catch (err) {
      // Backend trả lý do cụ thể, ví dụ đề chưa qua kiểm tra trước khi publish (FR-27)
      toast.error(apiErrorDetail(err) || "Cập nhật trạng thái thất bại", { duration: 8000 });
    }
  };

  const handleMetadataChange = async (
    testId: string,
    patch: { difficulty?: TestDifficulty; is_placement?: boolean }
  ) => {
    try {
      await updateTestMetadata(testId, patch);
      toast.success("Đã cập nhật độ khó / cờ Placement");
      testsCacheMap.clear();
      fetchTests(true);
    } catch (err) {
      toast.error(apiErrorDetail(err) || "Cập nhật metadata thất bại");
    }
  };

  const handleBulkStatus = async (newStatus: ContentStatus) => {
    if (selectedIds.length === 0) return;
    try {
      const res = await bulkUpdateTestStatus(selectedIds, newStatus);
      // Backend cập nhật từng đề; đề không hợp lệ nằm trong res.errors chứ không làm hỏng cả lô
      const failed: { test_id: string; detail: string }[] = res?.errors || [];
      const done = selectedIds.length - failed.length;
      if (done > 0) toast.success(`Đã cập nhật ${done}/${selectedIds.length} bài thi`);
      if (failed.length > 0) {
        const titleOf = (id: string) => tests.find((t) => t.id === id)?.title || id;
        toast.error(failed.map((f) => `${titleOf(f.test_id)}: ${f.detail}`).join("\n"), { duration: 10000 });
      }
      setSelectedIds(failed.map((f) => f.test_id));
      testsCacheMap.clear();
      fetchTests(true);
    } catch (_) {
      toast.error("Lỗi khi cập nhật hàng loạt");
    }
  };

  const handleDelete = async (testId: string, title: string) => {
    if (!confirm(`Bạn có chắc muốn xóa bài thi "${title}"?`)) return;
    try {
      await deleteTest(testId);
      toast.success("Xóa bài thi thành công");
      setSelectedIds((prev) => prev.filter((id) => id !== testId));
      testsCacheMap.clear();
      fetchTests(true);
    } catch (_) {
      toast.error("Xóa bài thi thất bại");
    }
  };

  const toggleSelectAll = (checked: boolean) => {
    setSelectedIds(checked ? tests.map((t) => t.id) : []);
  };

  const toggleSelectOne = (id: string) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const resetAllFilters = () => {
    setSkill(undefined);
    setStatus(undefined);
    setTestSetId(undefined);
    setDifficulty(undefined);
    setIsPlacement(undefined);
    setAllowedMode(undefined);
    setSortBy("newest");
    setSearch("");
    setPage(1);
    setSelectedIds([]);
  };

  const hasActiveFilters = Boolean(
    skill || status || testSetId || difficulty || isPlacement !== undefined || allowedMode || search || sortBy !== "newest"
  );

  return {
    page, setPage, limit, skill, status, setStatus, testSetId, setTestSetId,
    difficulty, setDifficulty, isPlacement, setIsPlacement, allowedMode, setAllowedMode, sortBy, setSortBy, search, setSearch,
    tests, total, testSets, selectedIds, loading, isRefreshing, isPendingTransition, hasActiveFilters,
    handleTabClick, handleStatusChange, handleMetadataChange, handleBulkStatus, handleDelete, toggleSelectAll, toggleSelectOne,
    resetAllFilters,
    clearCacheAndRefresh: (silent = false) => {
      testsCacheMap.clear();
      fetchTests(silent);
    },
  };
}
