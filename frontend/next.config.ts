import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  output: "standalone", // required for the multi-stage Docker build (see frontend/Dockerfile)
};

export default nextConfig;
