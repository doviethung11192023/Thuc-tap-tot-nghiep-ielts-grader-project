/**
 * Dọn dữ liệu cá nhân lưu tạm khi tài khoản đăng nhập trong tab thay đổi.
 *
 * Đăng xuất rồi đăng nhập không tải lại trang, nên biến ở cấp module vẫn giữ dữ liệu của người trước.
 * Nơi nào lưu tạm dữ liệu riêng của từng người thì tự đăng ký hàm dọn bằng `onAccountChange`.
 */
type AccountChangeListener = (userId: string | null) => void;

const listeners = new Set<AccountChangeListener>();
// undefined = chưa biết ai đăng nhập (tab vừa mở, chưa có gì để dọn)
let currentAccountId: string | null | undefined;
let accountEpoch = 0;

export function onAccountChange(listener: AccountChangeListener): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

/** Tăng mỗi lần đổi tài khoản: request bắt đầu ở lượt trước mà về trễ thì không được ghi vào bộ nhớ tạm. */
export function getAccountEpoch(): number {
  return accountEpoch;
}

/** useAuth gọi mỗi khi biết phiên hiện tại, trước khi giao diện nhận tài khoản mới. */
export function setCurrentAccount(userId: string | null): void {
  const previous = currentAccountId;
  currentAccountId = userId;
  if (previous === undefined || previous === userId) return;
  accountEpoch += 1;
  listeners.forEach((notify) => notify(userId));
}
