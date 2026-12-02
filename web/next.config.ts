import type { NextConfig } from "next";
import path from "path";

const nextConfig: NextConfig = {
  // Pin the workspace root to this app directory. The repo has lockfiles in
  // both the parent (legacy site) and here; without this, Next infers the
  // parent as root, which breaks file tracing / Vercel deploys of `web/`.
  turbopack: {
    root: path.join(__dirname),
  },
  // The archived 2021 static site lives in public/2021 and uses relative paths, so /2021 must land on the real index.html URL rather than be rewritten.
  // The archive is an unlisted route, so ask search engines not to index it.
  async headers() {
    return [
      {
        source: "/2021/:path*",
        headers: [{ key: "X-Robots-Tag", value: "noindex, nofollow" }],
      },
    ];
  },
  async redirects() {
    return [
      {
        source: "/2021",
        destination: "/2021/index.html",
        permanent: false,
      },
    ];
  },
};

export default nextConfig;
