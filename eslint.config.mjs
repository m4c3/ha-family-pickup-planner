export default [{
  files: ["custom_components/**/frontend/*.js"],
  languageOptions: {
    ecmaVersion: "latest",
    sourceType: "script",
    globals: Object.fromEntries([
      "window", "document", "customElements", "HTMLElement", "CustomEvent",
      "Event", "URL", "URLSearchParams", "navigator", "console", "setTimeout",
      "clearTimeout", "setInterval", "clearInterval", "requestAnimationFrame",
      "cancelAnimationFrame", "ResizeObserver", "MutationObserver",
      "localStorage", "sessionStorage", "fetch", "location", "performance",
      "AbortController", "matchMedia", "getComputedStyle", "DOMParser",
      "queueMicrotask", "structuredClone", "CSS"
    ].map(name => [name, "readonly"]))
  },
  rules: {
    "no-undef": "error",
    "no-unused-vars": ["error", {args: "none", caughtErrors: "none"}],
    "no-unreachable": "error",
    "no-dupe-keys": "error",
    "no-dupe-class-members": "error",
    "no-constant-condition": ["error", {checkLoops: false}]
  }
}];
