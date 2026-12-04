/**
 * Tiện ích quản lý Kho nhận xét mẫu của Expert (Expert Comment Snippets).
 * Lưu trữ tại client (localStorage) cho tốc độ 0ms, không phụ thuộc mạng,
 * không cần tạo bảng thứ 34 trong DB.
 */

export interface SnippetItem {
  id: string;
  category: "TA" | "TR" | "CC" | "LR" | "GRA" | "FC" | "P" | "GENERAL";
  title: string;
  content: string;
}

const STORAGE_KEY = "ielts_expert_snippets_v1";
const SEED_VERSION_KEY = "ielts_expert_snippets_seeded_v2";

export const DEFAULT_SNIPPETS: SnippetItem[] = [
  // Writing - TR / TA
  {
    id: "sn-tr-1",
    category: "TR",
    title: "Band 6.0: Đầy đủ ý nhưng thiếu chiều sâu",
    content: "Thí sinh đã giải quyết được các yêu cầu chính của đề bài, tuy nhiên một số luận điểm ở thân bài còn phát triển sơ sài và thiếu ví dụ thực tế minh họa."
  },
  {
    id: "sn-tr-2",
    category: "TR",
    title: "Band 7.0: Luận điểm thuyết phục, mở rộng tốt",
    content: "Mở bài và kết bài rõ ràng. Các luận điểm chính được trình bày logic, có dẫn chứng phù hợp và nhất quán trong việc thể hiện quan điểm cá nhân xuyên suốt bài viết."
  },
  {
    id: "sn-ta-1",
    category: "TA",
    title: "Task 1: Thiếu Overview tổng quan",
    content: "Bài viết liệt kê số liệu chi tiết nhưng thiếu đoạn Overview khái quát xu hướng chính (hoặc các đặc điểm nổi bật nhất của biểu đồ), khiến tiêu chí TA bị khống chế ở Band 5.0."
  },

  // Writing - CC
  {
    id: "sn-cc-1",
    category: "CC",
    title: "Band 6.0: Lạm dụng liên từ nối",
    content: "Các phương tiện liên kết câu được sử dụng nhiều nhưng đôi chỗ còn gượng ép và lặp từ nối (Furthermore, In addition, However). Cần cải thiện tính liên kết tự nhiên giữa các ý."
  },
  {
    id: "sn-cc-2",
    category: "CC",
    title: "Band 7.0: Ngắt đoạn mạch lạc, chuyển ý mượt",
    content: "Bố cục các đoạn văn được tổ chức logic, mỗi đoạn tập trung vào một chủ đề rõ ràng với câu chủ đề (topic sentence) tốt."
  },

  // Writing / Speaking - LR
  {
    id: "sn-lr-1",
    category: "LR",
    title: "Band 6.0: Vốn từ đủ dùng nhưng sai collocation",
    content: "Thí sinh cố gắng sử dụng một số từ vựng nâng cao nhưng mắc lỗi kết hợp từ (inappropriate collocations) và dùng sai ngữ cảnh học thuật."
  },
  {
    id: "sn-lr-2",
    category: "LR",
    title: "Band 7.0: Từ vựng linh hoạt, ít lỗi chính tả",
    content: "Sử dụng linh hoạt các cụm từ chủ đề (topic-specific vocabulary) và paraphrase hiệu quả các từ khóa trong câu hỏi."
  },
  {
    id: "sn-lr-3",
    category: "LR",
    title: "Speaking: Lặp từ phổ thông & thiếu cụm tự nhiên",
    content: "Bài nói truyền tải được ý cơ bản nhưng còn lặp nhiều từ phổ thông; cần bổ sung collocations và cụm từ tự nhiên theo văn nói."
  },

  // Writing / Speaking - GRA
  {
    id: "sn-gra-1",
    category: "GRA",
    title: "Band 6.0: Câu ghép tốt nhưng lỗi mạo từ/chia thì",
    content: "Có sự kết hợp giữa câu đơn và câu phức, tuy nhiên vẫn còn mắc các lỗi cơ bản về mạo từ (a/an/the), danh từ số nhiều và sự hòa hợp giữa chủ ngữ - vị ngữ."
  },
  {
    id: "sn-gra-2",
    category: "GRA",
    title: "Band 7.0: Đa dạng cấu trúc phức (mệnh đề quan hệ, đảo ngữ)",
    content: "Kiểm soát tốt các cấu trúc câu phức tạp, phần lớn các câu không mắc lỗi ngữ pháp nghiêm trọng."
  },
  {
    id: "sn-gra-3",
    category: "GRA",
    title: "Speaking: Lỗi chia động từ & thiếu giới từ đi kèm",
    content: "Xuất hiện lỗi chia thì quá khứ và hòa hợp chủ-vị khi nói nhanh (ví dụ thiếu 'with'/'for' sau động từ). Cần luyện kiểm soát cấu trúc ngắn trước khi mở rộng câu phức."
  },

  // Speaking - FC & P & GENERAL
  {
    id: "sn-fc-1",
    category: "FC",
    title: "Band 6.0: Ngập ngừng tìm từ ngữ",
    content: "Thí sinh có khả năng duy trì câu trả lời dài nhưng thường xuyên ngập ngừng để tìm từ vựng hoặc cấu trúc câu, làm giảm tính tự nhiên của cuộc hội thoại."
  },
  {
    id: "sn-fc-2",
    category: "FC",
    title: "Band 5.0: Trả lời ngắn, dùng nhiều từ đệm (um/uh)",
    content: "Tần suất từ đệm ('um', 'uh') cao và câu trả lời còn ngắn, thiếu mở rộng theo nguyên nhân - ví dụ. Nên tập mở rộng mỗi câu trả lời thêm 2-3 ý phụ."
  },
  {
    id: "sn-fc-3",
    category: "FC",
    title: "Band 7.0: Mạch nói trôi chảy, phát triển ý tự nhiên",
    content: "Duy trì tốc độ nói ổn định với độ dài lượt nói tốt, sử dụng từ nối tự nhiên để chuyển ý và giải thích quan điểm thuyết phục."
  },
  {
    id: "sn-p-1",
    category: "P",
    title: "Phát âm: Nuốt âm đuôi và nối âm",
    content: "Chú ý phát âm rõ các âm cuối (/s/, /ed/, /t/) và ngữ điệu lên xuống tự nhiên khi kết thúc câu hỏi và câu trần thuật."
  },
  {
    id: "sn-p-2",
    category: "P",
    title: "Phát âm: Chất lượng bản ghi / âm vị chưa rõ",
    content: "Một số âm cuối và tổ hợp phụ âm bị nuốt khi nói nhanh, đồng thời âm thanh thu hơi nhỏ. Cần thu ở môi trường yên tĩnh, giữ khoảng cách micro ổn định và nhấn trọng âm từ rõ ràng."
  },
  {
    id: "sn-p-3",
    category: "P",
    title: "Phát âm Band 7.0: Dễ nghe, kiểm soát ngữ điệu tốt",
    content: "Phát âm tương đối chuẩn xác và dễ hiểu, có ngắt nhịp theo cụm nghĩa (chunking) và nhấn trọng âm câu giúp nổi bật ý chính."
  },
  {
    id: "sn-gen-1",
    category: "GENERAL",
    title: "Khuyến nghị chung: Luyện phản xạ Part 1 & Part 2",
    content: "Tập luyện thu âm mỗi ngày 1 chủ đề Part 2 trong 2 phút, kiểm tra lại transcript để loại bỏ từ đệm và tự sửa lỗi chia thì/giới từ."
  }
];

export function loadExpertSnippets(): SnippetItem[] {
  if (typeof window === "undefined") return DEFAULT_SNIPPETS;
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(DEFAULT_SNIPPETS));
      localStorage.setItem(SEED_VERSION_KEY, "1");
      return DEFAULT_SNIPPETS;
    }
    const parsed: SnippetItem[] = JSON.parse(raw);
    if (!localStorage.getItem(SEED_VERSION_KEY) && Array.isArray(parsed)) {
      const existingIds = new Set(parsed.map((s) => s.id));
      const merged = [...parsed, ...DEFAULT_SNIPPETS.filter((d) => !existingIds.has(d.id))];
      localStorage.setItem(STORAGE_KEY, JSON.stringify(merged));
      localStorage.setItem(SEED_VERSION_KEY, "1");
      return merged;
    }
    return parsed;
  } catch (e) {
    console.warn("Lỗi đọc snippets từ localStorage:", e);
    return DEFAULT_SNIPPETS;
  }
}

export function saveExpertSnippet(item: Omit<SnippetItem, "id">): SnippetItem[] {
  const current = loadExpertSnippets();
  const newItem: SnippetItem = {
    ...item,
    id: `custom-${Date.now()}`
  };
  const updated = [newItem, ...current];
  if (typeof window !== "undefined") {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(updated));
  }
  return updated;
}

export function deleteExpertSnippet(id: string): SnippetItem[] {
  const current = loadExpertSnippets();
  const updated = current.filter(s => s.id !== id);
  if (typeof window !== "undefined") {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(updated));
  }
  return updated;
}
