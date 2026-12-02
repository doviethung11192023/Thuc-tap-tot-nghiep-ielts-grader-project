import test from 'node:test';
import assert from 'node:assert/strict';
import { examLoadFailureMessage, submitFailureMessage } from './attempt-submission.ts';

test('examLoadFailureMessage returns missing-test notice on 404 or 400', () => {
  assert.equal(
    examLoadFailureMessage(404, null),
    'Đề thi không tồn tại hoặc đường dẫn không hợp lệ.',
  );
  assert.equal(
    examLoadFailureMessage(null, 400),
    'Đề thi không tồn tại hoặc đường dẫn không hợp lệ.',
  );
  assert.equal(
    examLoadFailureMessage(400, 404),
    'Đề thi không tồn tại hoặc đường dẫn không hợp lệ.',
  );
});

test('examLoadFailureMessage returns network/server notice on 5xx or null status', () => {
  assert.equal(
    examLoadFailureMessage(500, null),
    'Không tải được đề thi. Hãy kiểm tra kết nối rồi tải lại trang.',
  );
  assert.equal(
    examLoadFailureMessage(null, null),
    'Không tải được đề thi. Hãy kiểm tra kết nối rồi tải lại trang.',
  );
});

test('submitFailureMessage warns to keep tab open when offline or autosave unsynced', () => {
  const expectedOffline =
    'Đang mất kết nối mạng. Không đóng hoặc tải lại trang — bài viết hiện mới được giữ trên màn hình, hãy kết nối mạng lại rồi bấm Nộp bài.';

  assert.equal(submitFailureMessage(new Error('Network Error'), { isOnline: false }), expectedOffline);
  assert.equal(submitFailureMessage(new Error('Network Error'), { isOnline: true, autosaveStatus: 'retrying' }), expectedOffline);
  assert.equal(submitFailureMessage(new Error('Network Error'), { isOnline: true, autosaveStatus: 'pending' }), expectedOffline);
  assert.equal(submitFailureMessage(new Error('Network Error'), { isOnline: true, autosaveStatus: 'saving' }), expectedOffline);
});

test('submitFailureMessage keeps server-saved message when online and synced', () => {
  assert.equal(
    submitFailureMessage(new Error('Request failed'), { isOnline: true, autosaveStatus: 'saved' }),
    'Chưa nộp được bài (có thể do mất kết nối). Bài làm vẫn được lưu trên máy chủ, hãy thử nộp lại.',
  );
});

test('submitFailureMessage prioritizes backend detail over fallback copy', () => {
  const axiosLikeErr = {
    isAxiosError: true,
    response: { data: { detail: 'Phiên làm bài đã hết hạn' } },
  };
  assert.equal(
    submitFailureMessage(axiosLikeErr, { isOnline: false, autosaveStatus: 'retrying' }),
    'Phiên làm bài đã hết hạn',
  );
});
