# Screenshot demo

This standalone page renders the production card with a synthetic Heeler-family fixture. No Home Assistant instance, external connection, real household details, or character artwork is used. It mocks the HA WebSocket responses and provides a minimal HA-like theme.

Generate the three PNG screenshots from the repository root:

```sh
npm install --no-save --ignore-scripts playwright@1.52.0
npx playwright install chromium
node docs/demo/screenshots.cjs
```

The documentation workflow generates desktop, mobile and conflict screenshots. The demo is read-only and does not send notifications or access a real HA instance.
