import type { NextConfig } from "next";
import withBundleAnalyzer from "@next/bundle-analyzer";

const bundleAnalyzer = withBundleAnalyzer({
  enabled: process.env.ANALYZE === "true",
});

// Header bảo mật cho mọi trang. Content-Security-Policy (có nonce, sinh mỗi request) đặt trong src/proxy.ts.
const securityHeaders = [
  // Chống clickjacking: không cho trang khác nhúng app vào iframe (CSP frame-ancestors cũng chặn)
  { key: "X-Frame-Options", value: "DENY" },
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  // Speaking cần micro của chính app; camera, vị trí không dùng
  { key: "Permissions-Policy", value: "microphone=(self), camera=(), geolocation=()" },
];

const nextConfig: NextConfig = {
  poweredByHeader: false,
  reactCompiler: true,
  experimental: {
    optimizePackageImports: ["lucide-react", "recharts", "date-fns", "motion"],
  },
  images: {
    formats: ["image/avif", "image/webp"],
    remotePatterns: [
      {
        protocol: "https",
        hostname: "*.r2.dev",
      },
      {
        protocol: "https",
        hostname: "*.supabase.co",
      },
    ],
  },
  async redirects() {
    return [
      { source: "/admin/logs", destination: "/admin/audit-logs", permanent: false },
      { source: "/dashboard", destination: "/learning-profile", permanent: false },
      { source: "/history", destination: "/test-practice/history", permanent: false },
    ];
  },
  async headers() {
    return [
      { source: "/:path*", headers: securityHeaders },
      {
        source: "/badges/:path*",
        headers: [
          {
            key: "Content-Security-Policy",
            value: "default-src 'none'; style-src 'none'; script-src 'none'; sandbox",
          },
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Cache-Control", value: "public, max-age=31536000, immutable" },
        ],
      },
    ];
  },
};

export default bundleAnalyzer(nextConfig);
