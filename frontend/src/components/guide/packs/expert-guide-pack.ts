import type { GuideRolePack } from "@/types/site-guide";

export const EXPERT_GUIDE_PACK: GuideRolePack = {
  role: "expert",
  title: "MoonBot · Chuyên gia",
  subtitle: "Quy trình chấm bài, SLA 48h & Tiêu chuẩn phản hồi IELTS",
  cards: [
    {
      id: "card-expert-sla",
      title: "Hàng đợi chấm bài & Thời hạn SLA",
      badge: "SOP-EX1",
      category: "Điều phối",
      summary:
        "Mỗi bài học viên gửi xin chấm lại hoặc yêu cầu Chuyên gia có mốc SLA rõ ràng nhằm đảm bảo học viên nhận phản hồi kịp thời.",
      sopSteps: [
        "Kiểm tra danh sách bài chờ nhận/đang chấm tại Hàng đợi Chuyên gia.",
        "Ưu tiên các bài gần hạn SLA trước; nếu quá tải hãy từ chối sớm để điều phối viên phân công lại.",
      ],
      targetId: "expert-queue-list",
      relatedRoute: "/expert/assignments",
      tourId: "tour-expert-flow",
    },
    {
      id: "card-expert-rubric",
      title: "Chấm Writing theo 4 tiêu chí TR / CC / LR / GRA",
      badge: "SOP-EX2",
      category: "Writing Rubric",
      summary:
        "Bám sát Band Descriptors chính thức: gắn inline annotation lên đoạn lỗi và đưa gợi ý nâng cấp cụ thể.",
      sopSteps: [
        "Gắn thẻ phân loại error, logic_issue, upgrade, strength ngay trên bài viết.",
        "Đảm bảo nhận xét tổng quan chỉ ra 1–2 hành động cải thiện rõ ràng cho lần viết sau.",
      ],
      relatedRoute: "/expert/assignments",
    },
    {
      id: "card-expert-rps",
      title: "Chỉ số hiệu suất RPS 30 ngày & Cấp bậc Chuyên gia",
      badge: "SOP-EX3",
      category: "Chất lượng",
      summary:
        "Hệ thống theo dõi tỷ lệ hoàn thành đúng hạn, độ tin cậy chấm điểm và xếp hạng hiệu suất 30 ngày.",
      sopSteps: [
        "Mở trang Hồ sơ Chuyên gia để xem RPS 30 ngày và lịch sử kỷ luật/thưởng.",
      ],
      relatedRoute: "/expert/profile",
    },
  ],
  tours: [
    {
      id: "tour-expert-flow",
      title: "Quy trình nhận & hoàn thành bài chấm",
      summary: "Nắm bắt khu vực Hàng đợi bài chấm và các cột mốc SLA.",
      estimatedTime: "~30 giây",
      role: "expert",
      steps: [
        {
          id: "ex-1",
          targetId: "expert-queue-list",
          title: "Hàng đợi bài chấm Chuyên gia",
          body: "Tất cả bài Writing/Speaking được điều phối cho bạn xuất hiện tại đây kèm trạng thái hạn SLA.",
          ctaLabel: "Đã nắm rõ",
        },
      ],
    },
  ],
  milestones: [
    {
      id: "ms-ex-queue",
      stepNumber: 1,
      title: "Kiểm tra hàng đợi bài chấm SLA",
      description: "Xem các bài ưu tiên sắp đến hạn và nhận chấm.",
      targetId: "expert-queue-list",
      tourId: "tour-expert-flow",
      route: "/expert/assignments",
      ctaLabel: "Soi hàng đợi bài chấm",
    },
  ],
  quickPrompts: [
    "SLA chấm bài Chuyên gia hoạt động thế nào?",
    "Quy trình gắn inline annotation cho bài Writing?",
  ],
};
