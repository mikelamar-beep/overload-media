const f = () => null; const h = { get: (t, k) => (k === "__esModule" ? true : k === "default" ? p : p), apply: () => p }; const p = new Proxy(f, h); module.exports = p;
