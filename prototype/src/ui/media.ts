// UI 层世界/角色补充视觉资产路径与淡入/预加载工具（保持 engine/ 零修改）

export const NODE_SCENE_BG_PATHS = {
  campfire: './assets/arenas/node_campfire.webp',
  sun: './assets/arenas/node_sun.webp',
  temperance: './assets/arenas/node_temperance.webp',
  judgment: './assets/arenas/node_judgment.webp',
  hanged: './assets/arenas/node_hanged.webp',
  altar: './assets/arenas/node_altar.webp',
} as const;

export function resolveCharAvatarArt(id: string): string {
  return `./assets/chars_avatar/${id}.webp`;
}
