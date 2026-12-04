"use client";

import React, { useState } from "react";
import { Eye, EyeOff } from "lucide-react";

export interface PasswordInputProps
  extends Omit<React.InputHTMLAttributes<HTMLInputElement>, "type"> {
  leftIcon?: React.ReactNode;
  showLabel?: string;
  hideLabel?: string;
  visible?: boolean;
  onVisibleChange?: (visible: boolean) => void;
}

export const PasswordInput = React.forwardRef<HTMLInputElement, PasswordInputProps>(
  (
    {
      leftIcon,
      showLabel = "Hiện mật khẩu",
      hideLabel = "Ẩn mật khẩu",
      visible,
      onVisibleChange,
      className = "",
      ...props
    },
    ref
  ) => {
    const [internalVisible, setInternalVisible] = useState(false);
    const isVisible = visible ?? internalVisible;

    const handleToggle = () => {
      const next = !isVisible;
      if (visible === undefined) {
        setInternalVisible(next);
      }
      onVisibleChange?.(next);
    };

    const paddingClass = leftIcon ? "pl-10 pr-10" : "pr-10";

    return (
      <div className="relative">
        {leftIcon && (
          <span
            aria-hidden="true"
            className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-zinc-400 flex items-center"
          >
            {leftIcon}
          </span>
        )}
        <input
          ref={ref}
          type={isVisible ? "text" : "password"}
          className={`${className} ${paddingClass} [&::-ms-reveal]:hidden [&::-ms-clear]:hidden`.trim()}
          {...props}
        />
        <button
          type="button"
          aria-label={isVisible ? hideLabel : showLabel}
          aria-pressed={isVisible}
          onClick={handleToggle}
          className="absolute right-2.5 top-1/2 -translate-y-1/2 p-1 rounded text-zinc-400 hover:text-zinc-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#932120]/40 transition-colors cursor-pointer"
        >
          {isVisible ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
        </button>
      </div>
    );
  }
);

PasswordInput.displayName = "PasswordInput";
