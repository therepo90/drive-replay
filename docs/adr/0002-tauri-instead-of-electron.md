# 0002: Tauri instead of Electron

Status: accepted

## Context

Engineers open recordings from a local disk, so the page should also run as a desktop application.

## Decision

The desktop shell is Tauri 2. It shows the same Angular build; there is no desktop-only frontend code.

## Consequences

- Tauri uses the system's web view, so the package does not contain a browser. Electron ships Chromium and Node.js with every application.
- The web view differs between systems (WebView2, WebKit), so video formats and WebGL have to be checked on each. Electron would behave the
  same everywhere.
- Tauri adds a nonce to the content security policy, which makes browsers ignore `'unsafe-inline'` and block the styles Angular adds at run time. The
  configuration therefore switches this modification off for `style-src` only; scripts stay protected.
- Native code is written in Rust instead of Node.js.
- The Python server is a separate process for now. Tauri can bundle it as a sidecar.
