"use client";

import React, { useEffect, useState } from 'react';
import { ImageOff, RefreshCw } from 'lucide-react';

interface ExamDiagramImageProps {
  src: string;
  alt: string;
  className?: string;
  onErrorStateChange?: (failed: boolean) => void;
}

function ExamDiagramImageInner({
  src,
  alt,
  className,
  onErrorStateChange,
}: ExamDiagramImageProps) {
  const [failed, setFailed] = useState(false);
  const [retryKey, setRetryKey] = useState(0);

  useEffect(() => {
    onErrorStateChange?.(failed);
  }, [failed, onErrorStateChange]);

  const resolvedSrc =
    retryKey > 0 ? `${src}${src.includes('?') ? '&' : '?'}retry=${retryKey}` : src;

  if (failed) {
    return (
      <div
        role="alert"
        className="flex flex-col items-center justify-center gap-3 p-6 text-center bg-amber-50/70 border border-amber-200 rounded-xl text-zinc-700"
      >
        <div className="w-10 h-10 rounded-full bg-amber-100 flex items-center justify-center text-amber-700">
          <ImageOff className="w-5 h-5" />
        </div>
        <div className="space-y-1 max-w-md">
          <p className="text-sm font-bold text-zinc-900">
            Không thể tải hình ảnh bản đồ / sơ đồ
          </p>
          <p className="text-xs text-zinc-600 leading-relaxed">
            Không thể tải hình ảnh bản đồ / sơ đồ. Vui lòng kiểm tra kết nối và thử tải lại.
          </p>
        </div>
        <button
          type="button"
          onClick={() => {
            setRetryKey((k) => k + 1);
            setFailed(false);
          }}
          className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg border border-amber-300 bg-white hover:bg-amber-50 text-xs font-bold text-amber-900 shadow-2xs transition-colors cursor-pointer"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          <span>Thử tải lại ảnh</span>
        </button>
      </div>
    );
  }

  return (
    <img
      src={resolvedSrc}
      alt={alt}
      onError={() => setFailed(true)}
      className={className}
    />
  );
}

export const ExamDiagramImage: React.FC<ExamDiagramImageProps> = (props) => {
  return <ExamDiagramImageInner key={props.src} {...props} />;
};
