/** Runtime GLB -> plain GLB that Blender can import (no compression, no textures). node unpack.mjs <in.glb> <out.glb> */
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dequantize, prune } from '@gltf-transform/functions';
import { MeshoptDecoder } from 'meshoptimizer';

const [input, output] = process.argv.slice(2);
await MeshoptDecoder.ready;
const doc = await new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder }).read(input);
for (const t of doc.getRoot().listTextures()) t.dispose();
await doc.transform(dequantize(), prune());
for (const e of doc.getRoot().listExtensionsUsed()) e.dispose();
await new NodeIO().write(output, doc);
