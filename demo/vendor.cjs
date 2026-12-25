// Refresh the committed browser dependency with Node and the versions below.
// npm install --no-save --no-package-lock three@0.160.0 esbuild@0.28.2
// node demo/vendor.cjs
const fs = require('node:fs');
const path = require('node:path');
const source = fs.readFileSync(path.join(__dirname, 'scenes3d.js'), 'utf8');
const symbols = [...new Set(Array.from(source.matchAll(/\bTHREE\.(\w+)/g), match => match[1]))];
const three = path.dirname(path.dirname(require.resolve('three')));
const license = fs.readFileSync(path.join(three, 'LICENSE'), 'utf8');
require('esbuild').buildSync({
  stdin: {
    contents: 'export {' + symbols.join(',') + '} from "three";' +
      'export {OrbitControls} from "three/addons/controls/OrbitControls.js";' +
      'export {RoundedBoxGeometry} from "three/addons/geometries/RoundedBoxGeometry.js";',
    resolveDir: __dirname
  },
  nodePaths: [path.dirname(three)],
  supported: { 'template-literal': false },
  bundle: true, minify: true, globalName: 'RS3D', format: 'iife',
  banner: {js: '/* three.js r160 · see demo/vendor.cjs\n' + license.trim() + '\n*/'},
  outfile: path.join(__dirname, '../docs/js/three.min.js')
});
