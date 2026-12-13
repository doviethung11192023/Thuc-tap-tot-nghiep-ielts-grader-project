import { STUDENT_CONCEPT_CARDS } from "./student-cards";
import type { GuideMilestoneDef, GuideRolePack, GuideTourDef } from "@/types/site-guide";

export const STUDENT_MILESTONES: GuideMilestoneDef[] = [
  {
    id: "ms-placement",
    stepNumber: 1,
    title: "Đo trình độ đầu vào (Placement)",
    description: "Xác định Band nền tảng Reading & Listening để cá nhân hóa lộ trình.",
    targetId: "lp-next-step",
    route: "/learning-profile?tab=overview",
    ctaLabel: "Soi vị trí Test đầu vào",
  },
  {
    id: "ms-goal",
    stepNumber: 2,
    title: "Thiết lập Band mục tiêu & Ngày thi",
    description: "Cho thuật toán biết đích đến để tính Band Gap và ưu tiên kỹ năng yếu.",
    targetId: "lp-banner",
    route: "/learning-profile?tab=overview",
    ctaLabel: "Soi khu vực Mục tiêu",
  },
  {
    id: "ms-first-practice",
    stepNumber: 3,
    title: "Hoàn thành bài luyện hoặc Micro-Skill đầu tiên",
    description: "Bắt đầu chuỗi Streak ngày học, mở khóa huy hiệu và thử MoonBot Gia sư Anti-Spoiler.",
    targetId: "tp-direct-tests",
    tourId: "tour-test-practice",
    route: "/test-practice?tab=explore",
    ctaLabel: "Đi tới Kho đề luyện",
  },
  {
    id: "ms-active-review",
    stepNumber: 4,
    title: "Xem lại bài chấm & rút kinh nghiệm 4 bước",
    description: "Kiểm tra Radar lịch sử và đối chiếu dẫn chứng ở màn hình Chi tiết.",
    targetId: "tp-history-widget",
    tourId: "tour-review-loop",
    route: "/test-practice?tab=explore",
    ctaLabel: "Soi lịch sử & Radar",
  },
];

export const STUDENT_TOURS: GuideTourDef[] = [
  {
    id: "tour-learning-profile",
    title: "Khám phá Hồ sơ học tập & Lộ trình",
    summary: "Hiểu cách đọc Band Radar, Streak và thẻ Đề xuất bước tiếp theo trong 45 giây.",
    estimatedTime: "~45 giây",
    role: "student",
    steps: [
      {
        id: "tlp-1",
        targetId: "lp-banner",
        title: "Trung tâm Mục tiêu Band",
        body: "Nơi bạn thiết lập Band mục tiêu và ngày thi dự kiến. Mọi đề xuất học hàng ngày đều bám theo cột mốc này.",
      },
      {
        id: "tlp-2",
        targetId: "lp-streak",
        title: "Chuỗi Streak & Huy hiệu mỗi ngày",
        body: "Hoàn thành ít nhất 1 bài luyện tập đạt chuẩn để giữ lửa Streak và mở khóa huy hiệu.",
      },
      {
        id: "tlp-3",
        targetId: "lp-bands-radar",
        title: "Biểu đồ Radar & Overall 4 kỹ năng",
        body: "Xem cân bằng giữa Listening, Reading, Writing và Speaking theo quy chuẩn làm tròn 0.25 của IELTS.",
      },
      {
        id: "tlp-4",
        targetId: "lp-next-step",
        title: "Gợi ý bước đi thông minh",
        body: "Hệ thống tự chọn bài phù hợp nhất với điểm yếu hiện tại để bạn không mất thời gian tìm đề.",
        ctaLabel: "Hoàn tất tour",
      },
    ],
  },
  {
    id: "tour-test-practice",
    title: "Chọn đúng chế độ Practice, Mock & Micro-Skill",
    summary: "Phân biệt bộ đề đầy đủ, đề từng kỹ năng và kho bài tập theo dạng câu hỏi.",
    estimatedTime: "~45 giây",
    role: "student",
    steps: [
      {
        id: "ttp-1",
        targetId: "tp-mock-launcher",
        title: "Bộ đề Thi thử IELTS chuẩn thời gian",
        body: "Phù hợp để tổng kiểm tra áp lực phòng thi. Chế độ Mock sẽ tắt gợi ý AI để giữ tính khách quan.",
      },
      {
        id: "ttp-2",
        targetId: "tp-direct-tests",
        title: "Kho đề 4 kỹ năng (Practice / Mock)",
        body: "Chọn chế độ Practice ở Reading & Listening nếu muốn đồng hành cùng MoonBot Gia sư AI Anti-Spoiler.",
      },
      {
        id: "ttp-3",
        targetId: "tp-by-type-grid",
        title: "Kho bài tập theo Dạng câu hỏi",
        body: "Nhắm thẳng dạng hay mất điểm như True/False/Not Given hoặc Matching để luyện tập trung ngắn.",
        ctaLabel: "Đã nắm rõ",
      },
    ],
  },
  {
    id: "tour-review-loop",
    title: "Quy trình 4 bước xem lại bài chấm hiệu quả",
    summary: "Cách dùng Radar lịch sử và màn hình Chi tiết để sửa lỗi dứt điểm.",
    estimatedTime: "~30 giây",
    role: "student",
    steps: [
      {
        id: "trl-1",
        targetId: "tp-history-widget",
        title: "Lịch sử & Radar năng lực thực chiến",
        body: "Theo dõi toàn bộ bài đã chấm gần đây và mở ngay trang Tóm tắt hoặc Chi tiết chỉ bằng 1 chạm.",
      },
      {
        id: "trl-2",
        targetId: "lp-badges",
        title: "Tích lũy cột mốc Huy hiệu",
        body: "Mỗi lần sửa lỗi và hoàn thiện bài luyện đều góp phần mở khóa huy hiệu mới trên hồ sơ của bạn.",
        ctaLabel: "Xong rồi",
      },
    ],
  },
];

export const STUDENT_GUIDE_PACK: GuideRolePack = {
  role: "student",
  title: "MoonBot · Hướng dẫn",
  subtitle: "Cầm tay chỉ việc toàn trang & Giải mã luật MoonLab",
  cards: STUDENT_CONCEPT_CARDS,
  tours: STUDENT_TOURS,
  milestones: STUDENT_MILESTONES,
  quickPrompts: [
    "Điểm Overall IELTS trên MoonLab được tính và làm tròn ra sao?",
    "Khác nhau giữa chế độ Practice và Mock Exam là gì?",
    "Tôi mới vào thì nên làm gì đầu tiên?",
    "Làm sao xem giải thích câu sai và nhờ Chuyên gia chấm Writing?",
  ],
};
