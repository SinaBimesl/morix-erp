import { existsSync, readFileSync } from 'node:fs';
import { fileURLToPath, URL } from 'node:url';
import { resolve, extname } from 'node:path';

export const assetRoot = resolve(
  process.env.MORIX_ASSET_ROOT || fileURLToPath(new URL('../..', import.meta.url)),
);
const fontCandidates = [
  'fonts/Vazirmatn-Regular.woff2',
  'fonts/Vazirmatn[wght].woff2',
  'fonts/Vazir.ttf',
];
const fontFile = fontCandidates.find((name) => existsSync(resolve(assetRoot, name)));
export const assets = {
  '/brand/font': fontFile && resolve(assetRoot, fontFile),
  '/brand/font-bold': fontFile?.includes('Vazirmatn')
    ? resolve(
        assetRoot,
        existsSync(resolve(assetRoot, 'fonts/Vazirmatn-Bold.woff2'))
          ? 'fonts/Vazirmatn-Bold.woff2'
          : fontFile,
      )
    : existsSync(resolve(assetRoot, 'fonts/Vazir-Bold.ttf')) &&
      resolve(assetRoot, 'fonts/Vazir-Bold.ttf'),
  '/brand/logo.png': resolve(
    assetRoot,
    process.env.MORIX_LOGO_FILE || 'logo/png/02 Main White.png',
  ),
};
export function checkAssets() {
  for (const [url, path] of Object.entries(assets)) {
    if (!path || !existsSync(path))
      throw new Error(
        'Missing owner asset for ' +
          url +
          '. Provision fonts/ and logo/ or set MORIX_ASSET_ROOT. Sources are read-only.',
      );
  }
}
export function ownerAssets() {
  checkAssets();
  return {
    name: 'morix-owner-assets',
    configureServer(server) {
      server.middlewares.use((request, response, next) => {
        const path = assets[request.url?.split('?')[0]];
        if (!path) return next();
        response.setHeader(
          'Content-Type',
          extname(path) === '.png'
            ? 'image/png'
            : extname(path) === '.woff2'
              ? 'font/woff2'
              : 'font/ttf',
        );
        response.end(readFileSync(path));
      });
    },
    generateBundle() {
      for (const [url, path] of Object.entries(assets))
        this.emitFile({ type: 'asset', fileName: url.slice(1), source: readFileSync(path) });
    },
  };
}
if (process.argv[1] === fileURLToPath(import.meta.url)) {
  checkAssets();
  console.log('Owner fonts and logo available. Sources were read without modification.');
}
