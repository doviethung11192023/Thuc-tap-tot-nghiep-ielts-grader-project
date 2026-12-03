import type { GuideRolePack } from "@/types/site-guide";

export const ADMIN_GUIDE_PACK: GuideRolePack = {
  role: "admin",
  title: "MoonBot · Quản trị",
  subtitle: "Vận hành ngân hàng đề, điều phối chấm bài & FinOps AI",
  cards: [
    {
      id: "card-admin-kpi",
      title: "Tổng quan vận hành & Sức khỏe hệ thống",
      badge: "SOP-AD1",
      category: "Giám sát",
      summary:
        "Theo dõi tăng trưởng học viên, khối lượng bài nộp và tỷ lệ hoàn thành hàng ngày trên toàn nền tảng.",
      sopSteps: [
        "Kiểm tra nhanh thẻ KPI tại trang Thống kê để phát hiện bất thường lưu lượng.",
        "Chuyển sang Audit log hoặc Nhật ký lỗi nếu thấy hàng đợi ARQ tồn đọng.",
      ],
      targetId: "admin-kpi-overview",
      relatedRoute: "/admin/statistics",
      tourId: "tour-admin-ops",
    },
    {
      id: "card-admin-telemetry",
      title: "Telemetry & FinOps MoonBot (Gia sư vs Hướng dẫn)",
      badge: "SOP-AD2",
      category: "FinOps AI",
      summary:
        "Bảng Telemetry tách riêng namespace tutor (Gia sư phòng luyện R/L) và guide (Trợ lý hướng dẫn toàn trang) để kiểm soát token, TTFT và chi phí.",
      sopSteps: [
        "Mở Dữ liệu Lỗi & Cài đặt -> tab AI Tutor & chuyển bộ lọc Gia sư AI / Hướng dẫn.",
        "Dùng Test Ping để kiểm tra key provider thực tế trước khi bật cho học viên.",
      ],
      targetId: "admin-tutor-telemetry",
      relatedRoute: "/admin/settings",
      tourId: "tour-admin-ops",
    },
    {
      id: "card-admin-tests",
      title: "Quản lý Ngân hàng đề 4 kỹ năng & Micro-Skill",
      badge: "SOP-AD3",
      category: "Nội dung",
      summary:
        "Soạn, duyệt xuất bản Full Tests hoặc bài tập nhỏ theo dạng câu hỏi (Micro) và hiệu chỉnh độ khó IRT.",
      sopSteps: [
        "Mở Đề thi 4 Kỹ năng để duyệt xuất bản đề hoặc sinh nháp qua AI.",
      ],
      relatedRoute: "/admin/tests",
    },
  ],
  tours: [
    {
      id: "tour-admin-ops",
      title: "Giám sát KPI & FinOps AI MoonBot",
      summary: "Điểm danh khu vực Thống kê và Telemetry MoonBot trong 30 giây.",
      estimatedTime: "~30 giây",
      role: "admin",
      steps: [
        {
          id: "ad-1",
          targetId: "admin-kpi-overview",
          title: "Bảng KPI vận hành",
          body: "Tổng hợp số liệu học viên, bài thi và trạng thái hệ thống theo thời gian thực.",
        },
        {
          id: "ad-2",
          targetId: "admin-tutor-telemetry",
          title: "FinOps & Trace MoonBot",
          body: "Theo dõi TTFT, chi phí và chuyển đổi giữa Gia sư AI (tutor) với Hướng dẫn toàn trang (guide).",
          ctaLabel: "Hoàn tất",
        },
      ],
    },
  ],
  milestones: [
    {
      id: "ms-ad-stats",
      stepNumber: 1,
      title: "Rà soát KPI hệ thống",
      description: "Kiểm tra số liệu học viên và tỷ lệ hoàn thành.",
      targetId: "admin-kpi-overview",
      route: "/admin/statistics",
      ctaLabel: "Soi KPI hệ thống",
    },
    {
      id: "ms-ad-finops",
      stepNumber: 2,
      title: "Kiểm tra FinOps & Telemetry MoonBot",
      description: "Xem token & chi phí tách riêng cho tutor và guide.",
      targetId: "admin-tutor-telemetry",
      tourId: "tour-admin-ops",
      route: "/admin/settings",
      ctaLabel: "Soi Telemetry MoonBot",
    },
  ],
  quickPrompts: [
    "Cách xem tách biệt token giữa MoonBot Gia sư và MoonBot Hướng dẫn?",
    "Làm sao xuất bản đề thi mới trong Ngân hàng đề 4 kỹ năng?",
  ],
};
