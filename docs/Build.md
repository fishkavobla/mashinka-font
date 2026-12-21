# Build and verification

Run the commands from the repository root. The JSON masters are independent of the simulator. No network connection is needed after installing dependencies.

The release was built on Linux with Python 3.13, FreeType, Cairo, Node.js 26 and Chromium. Install Cairo development headers and pkg-config before installing Pycairo. Use the same FreeType and Pillow builds for matching rasterization. Font geometry and archives may vary across environments.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r tools/requirements.txt
npm install --no-save --package-lock=false playwright@1.65.0
python3 tools/build.py
python3 tools/verify.py
node tools/proofs.cjs
node tools/print.cjs
python3 tools/package.py
```

Set CHROMIUM to the browser executable if it differs from /usr/bin/chromium. To run optional browser checks, install Playwright's browser binaries and run `node tools/browsers.cjs`. Set ENGINE to chromium, firefox or webkit to test a specific engine. The test uses local files and intercepted browser requests.

The verifier checks font names, licenses, contours, spacing, blank characters, TTF and WOFF2 parity, contextual alternates and rasterization at eleven sizes. The packager checks PDF content, reads each ZIP back and writes SHA-256 checksums in dist.

To compare physical samples, print at 100%, check the 100 mm ruler and record the paper, device and date. The ten-position line below each sample checks pitch at 12 pt. Screen rendering alone cannot confirm how ink transfers to a particular paper.
