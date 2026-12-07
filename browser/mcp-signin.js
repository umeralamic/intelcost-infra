async () => {
  // Retired by D-1473 (2026-12-07). This script signed the MCP browser in as window-b, whose default workspace is a
  // founder workspace; the test browser now signs in only as an fx.* throwaway: browser/mcp-throwaway-signin.js.
  // The browser hook refuses this file before it runs, and the session server no longer hands out a session.
  throw new Error("Refused by D-1473: sign in with browser/mcp-throwaway-signin.js (an fx.* throwaway), never window-b.");
}
