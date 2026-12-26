#!/usr/bin/env node
/**
 * Cloudflare Workers Builds Static Asset Packager (zero native/Blender deps required in CI).
 * Packages:
 *   - web_gta_suwon/ (GTA 3D Open-World Engine + Devlog + Three.js vendor + Blender GLBs + 38k buildings) -> dist/
 *   - output/renders/showcase/*.png (24 Blender 4.0 EEVEE showcase renders) -> dist/renders/
 *   - output/*_build_report.json -> dist/data/
 * Enforces Cloudflare Workers Static Assets 25 MiB per-file safety check.
 */
import fs from 'node:fs';
import path from 'node:path';

const ROOT = process.cwd();
const DIST = path.join(ROOT, 'dist');
const MAX_ASSET_BYTES = 25 * 1024 * 1024; // Cloudflare Workers Static Assets 25 MiB limit

function copyDirRecursive(src, dst) {
  fs.mkdirSync(dst, { recursive: true });
  for (const entry of fs.readdirSync(src, { withFileTypes: true })) {
    const s = path.join(src, entry.name);
    const d = path.join(dst, entry.name);
    if (entry.isDirectory()) {
      copyDirRecursive(s, d);
    } else if (entry.isFile()) {
      fs.copyFileSync(s, d);
    }
  }
}

function collectFiles(dir, out = []) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) collectFiles(full, out);
    else if (entry.isFile()) out.push(full);
  }
  return out;
}

fs.rmSync(DIST, { recursive: true, force: true });
fs.mkdirSync(DIST, { recursive: true });

// 1. Copy GTA Open-World Web App + Devlog + Assets
copyDirRecursive(path.join(ROOT, 'web_gta_suwon'), DIST);

// 2. Copy 24 Blender 4.0 Showcase Renders
const rendersSrc = path.join(ROOT, 'output', 'renders', 'showcase');
const rendersDst = path.join(DIST, 'renders');
if (fs.existsSync(rendersSrc)) {
  copyDirRecursive(rendersSrc, rendersDst);
}

// 3. Copy Build Reports & Devlog Markdown
const dataDst = path.join(DIST, 'data');
fs.mkdirSync(dataDst, { recursive: true });
for (const fname of ['hanbom_build_report.json', 'suwon_master_build_report.json']) {
  const p = path.join(ROOT, 'output', fname);
  if (fs.existsSync(p)) fs.copyFileSync(p, path.join(dataDst, fname));
}
if (fs.existsSync(path.join(ROOT, 'DEVLOG.md'))) {
  fs.copyFileSync(path.join(ROOT, 'DEVLOG.md'), path.join(DIST, 'DEVLOG.md'));
}

// 4. Write _headers for optimal Cloudflare edge caching of static 3D GLB/BIN/PNG assets
const headersContent = `/assets/*
  Cache-Control: public, max-age=31536000, immutable

/vendor/*
  Cache-Control: public, max-age=31536000, immutable

/renders/*
  Cache-Control: public, max-age=604800

/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
`;
fs.writeFileSync(path.join(DIST, '_headers'), headersContent, 'utf8');

// 5. Audit every packaged asset against Cloudflare's 25 MiB limit
const allFiles = collectFiles(DIST);
let totalBytes = 0;
let maxBytes = 0;
let maxFile = '';
for (const f of allFiles) {
  const sz = fs.statSync(f).size;
  totalBytes += sz;
  if (sz > maxBytes) {
    maxBytes = sz;
    maxFile = path.relative(DIST, f);
  }
  if (sz > MAX_ASSET_BYTES) {
    console.error(`[BUILD ERROR] Asset exceeds Cloudflare 25 MiB limit: ${f} (${(sz / 1024 / 1024).toFixed(2)} MiB)`);
    process.exit(1);
  }
}

console.log(
  JSON.stringify(
    {
      event: 'build_complete',
      dist_files: allFiles.length,
      total_mb: Number((totalBytes / 1024 / 1024).toFixed(2)),
      largest_file: maxFile,
      largest_mb: Number((maxBytes / 1024 / 1024).toFixed(2)),
    },
    null,
    2
  )
);
