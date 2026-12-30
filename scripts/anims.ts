/**
 * Reading a class animation package that ships in two files (asset-contract §5, "Two clip files"):
 * the first file, and what comes in the background after it. The result is one document with one
 * skeleton and every clip, as the checks need it.
 */
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import type { Document } from '@gltf-transform/core';
import { mergeDocuments } from '@gltf-transform/functions';

/** The manifest's `files` entries that hold clips, in the order a game loads them. */
export const ANIM_FILES = ['animations', 'animationsLater'] as const;
type Files = Partial<Record<(typeof ANIM_FILES)[number], string>>;

export async function readClips(read: (file: string) => Promise<Document>, manifestPath: string): Promise<Document> {
  const files = (JSON.parse(readFileSync(manifestPath, 'utf8')) as { files: Files }).files, dir = dirname(manifestPath);
  const [first, ...rest] = await Promise.all(ANIM_FILES.flatMap((k) => (files[k] ? [read(join(dir, files[k]!))] : [])));
  if (!first) throw new Error(`${manifestPath} names no animation file`);
  const bones = new Map(first.getRoot().listNodes().map((n) => [n.getName(), n]));
  for (const doc of rest) {
    const map = mergeDocuments(first, doc);
    for (const a of doc.getRoot().listAnimations()) for (const c of (map.get(a) as typeof a).listChannels()) {
      const own = bones.get(c.getTargetNode()!.getName());
      if (!own) throw new Error(`${manifestPath}: the later clips move '${c.getTargetNode()!.getName()}', which the first file lacks`);
      c.setTargetNode(own);
    }
    for (const x of [...doc.getRoot().listScenes(), ...doc.getRoot().listNodes()]) map.get(x)!.dispose();
  }
  return first;
}
