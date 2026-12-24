/** @type {import('next').NextConfig} */
const basePath = process.env.GITHUB_PAGES === 'true' ? '/nexvora-space-workbench' : '';
const nextConfig = {
  output: 'export', basePath, assetPrefix: basePath || undefined,
  env: { NEXT_PUBLIC_BASE_PATH: basePath },
  images: { unoptimized: true }, turbopack: { root: process.cwd() }
};
export default nextConfig;
