const { getDefaultConfig } = require('expo/metro-config'); const path = require('path');
const c = getDefaultConfig(__dirname); const prev = c.resolver.resolveRequest;
c.resolver.resolveRequest = (ctx, name, platform) => /^firebase\//.test(name) ? { type: 'sourceFile', filePath: path.join(__dirname, 'demo/fb.js') } : (prev || ctx.resolveRequest)(ctx, name, platform);
module.exports = c;
