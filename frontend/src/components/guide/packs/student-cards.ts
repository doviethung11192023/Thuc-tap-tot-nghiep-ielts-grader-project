import type { GuideConceptCard } from "@/types/site-guide";

export const STUDENT_CONCEPT_CARDS: GuideConceptCard[] = [
  {
    id: "card-band-formula",
    title: "Công thức tính Band Overall & Làm tròn 0.25",
    badge: "HD-01",
    category: "Đánh giá năng lực",
    summary:
      "Overall IELTS được tính từ trung bình cộng 4 kỹ năng đã có điểm, rồi làm tròn đến nấc 0.5 gần nhất theo quy chuẩn IELTS quốc tế.",
    formula: "Trung bình 4 kỹ năng: .25 → .5 | .75 → +1.0 | .125 → .0",
    sopSteps: [
      "Hoàn thành ít nhất 1 bài ở mỗi kỹ năng để điểm Overall phản ánh cân bằng.",
      "Nhấn vào ô điểm từng kỹ năng trên Radar để xem xu hướng tiến bộ gần nhất.",
    ],
    targetId: "lp-bands-radar",
    relatedRoute: "/learning-profile?tab=overview",
  },
  {
    id: "card-placement-test",
    title: "Bài test đầu vào (Placement) xác định trình độ",
    badge: "HD-02",
    category: "Khởi đầu",
    summary:
      "Bài kiểm tra nhanh Listening & Reading giúp hệ thống đo Band hiện tại trước khi đề xuất lộ trình cá nhân hóa.",
    sopSteps: [
      "Chọn bài Test đầu vào khi mới tạo tài khoản hoặc khi muốn hiệu chỉnh lại mốc năng lực.",
      "Trong phòng làm bài Placement, MoonBot tự động ẩn để đảm bảo tính trung thực thi cử.",
    ],
    targetId: "lp-next-step",
    relatedRoute: "/learning-profile/placement",
  },
  {
    id: "card-goal-engine",
    title: "Mục tiêu Band (Goal) & Thuật toán Next-Step",
    badge: "HD-03",
    category: "Lộ trình",
    summary:
      "Khi bạn đặt Band mục tiêu và ngày thi dự kiến, hệ thống tính khoảng cách (Band Gap) để ưu tiên đúng kỹ năng yếu nhất.",
    sopSteps: [
      "Nhấn nút Cài đặt mục tiêu để nhập Target Band (vd: 7.0) và ngày thi.",
      "Theo dõi thẻ Đề xuất bước tiếp theo mỗi ngày để làm đúng bài giúp kéo Band nhanh nhất.",
    ],
    targetId: "lp-banner",
    tourId: "tour-learning-profile",
  },
  {
    id: "card-streak-xp",
    title: "Chuỗi ngày học (Streak) & Thẻ đóng băng",
    badge: "HD-04",
    category: "Động lực",
    summary:
      "Mỗi ngày hoàn thành tối thiểu 1 bài hợp lệ sẽ duy trì chuỗi Streak liên tục và tích lũy cột mốc mở khóa huy hiệu.",
    sopSteps: [
      "Hoàn thành 1 bài luyện tập đạt chuẩn (Reading/Listening ≥ 5 câu, Writing ≥ 100 từ hoặc Speaking hoàn tất) mỗi ngày để giữ Streak.",
      "Duy trì chuỗi 7 hoặc 14 ngày để nhận thẻ đóng băng (Freeze) tự động bảo vệ khi lỡ nghỉ một ngày.",
    ],
    targetId: "lp-streak",
  },
  {
    id: "card-badges",
    title: "Huy hiệu thành tích & Cách gắn lên hồ sơ",
    badge: "HD-05",
    category: "Động lực",
    summary:
      "Huy hiệu được trao tự động khi bạn đạt cột mốc về Streak, Band score hoặc số lượng bài hoàn thành.",
    sopSteps: [
      "Mở khu vực Huy hiệu để kiểm tra điều kiện mở khóa của từng huy hiệu đang mờ.",
      "Gắn huy hiệu đã đạt lên hồ sơ cá nhân tại trang Tài khoản.",
    ],
    targetId: "lp-badges",
  },
  {
    id: "card-practice-vs-mock",
    title: "Luyện tập (Practice) vs Thi thử (Mock Exam)",
    badge: "HD-06",
    category: "Làm bài",
    summary:
      "Practice cho phép mở MoonBot Gia sư gợi ý từng bước; Mock Exam mô phỏng phòng thi thật với đồng hồ nghiêm ngặt và khóa AI.",
    sopSteps: [
      "Dùng Practice khi đang học kỹ thuật làm bài hoặc muốn tra dẫn chứng từng đoạn.",
      "Chuyển sang Mock Exam khi cần kiểm tra sức bền thời gian và điểm số sát thi thật.",
    ],
    targetId: "tp-direct-tests",
    tourId: "tour-test-practice",
  },
  {
    id: "card-micro-drill",
    title: "Luyện chuyên sâu theo Dạng câu hỏi (Micro-Skill)",
    badge: "HD-07",
    category: "Làm bài",
    summary:
      "Kho bài tập chia nhỏ theo từng dạng như True/False/Not Given, Matching Headings, Map Labelling để sửa dứt điểm điểm yếu.",
    sopSteps: [
      "Mở tab Kho bài tập theo dạng trên trang Luyện thi 4 Kỹ năng.",
      "Lọc theo kỹ năng Reading/Listening và dạng câu hỏi bạn hay sai nhất.",
    ],
    targetId: "tp-by-type-grid",
    relatedRoute: "/test-practice?tab=by-type",
  },
  {
    id: "card-ai-tutor-room",
    title: "MoonBot Gia sư AI (Anti-Spoiler 3 tầng)",
    badge: "HD-08",
    category: "Trợ lý phòng luyện",
    summary:
      "Trong phòng Reading/Listening chế độ Practice, MoonBot chuyển sang chế độ Gia sư AI: chỉ gợi ý manh mối trước, không lộ đáp án thô.",
    sopSteps: [
      "Tầng 1 gợi ý từ khóa & vùng đoạn văn cần đọc.",
      "Tầng 2–3 hướng dẫn bẫy paraphrase; chỉ mở đáp án khi bạn chủ động bấm Mở khóa.",
    ],
    relatedRoute: "/test-practice?tab=explore",
  },
  {
    id: "card-writing-ai",
    title: "Phòng luyện Writing AI & Xin Chuyên gia chấm lại",
    badge: "HD-09",
    category: "Writing & Speaking",
    summary:
      "Bài viết được chấm chi tiết theo 4 tiêu chí IELTS (TR, CC, LR, GRA) kèm gợi ý nâng cấp câu và tùy chọn gửi Chuyên gia duyệt lại.",
    sopSteps: [
      "Hoàn thành bài viết và xem bảng phân tích 4 tiêu chí tại màn hình kết quả.",
      "Nếu cần phản hồi chuyên sâu từ giảng viên, nhấn nút Xin Chuyên gia chấm lại.",
    ],
    targetId: "writing-lab-cta",
    relatedRoute: "/history",
  },
  {
    id: "card-review-sop",
    title: "Quy trình 4 bước xem lại bài chấm (Active Review)",
    badge: "HD-10",
    category: "Xem lại bài",
    summary:
      "Xem lại bài sai có hệ thống giúp tăng Band nhanh hơn làm thật nhiều đề mới mà không rút kinh nghiệm.",
    sopSteps: [
      "Bước 1: Nhìn tổng quan Band & phân bổ đúng/sai theo từng dạng câu hỏi.",
      "Bước 2: Mở Chi tiết bài làm để đối chiếu đáp án của bạn với đáp án chuẩn.",
      "Bước 3: Đọc phần giải thích dẫn chứng & từ khóa paraphrase ngay cạnh câu hỏi.",
      "Bước 4: Quay lại Kho theo dạng hoặc nhờ Chuyên gia chấm lại ở Writing/Speaking.",
    ],
    targetId: "tp-history-widget",
    tourId: "tour-review-loop",
  },
];
