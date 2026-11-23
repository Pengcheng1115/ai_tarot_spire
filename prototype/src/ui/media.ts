// UI 层世界/角色补充视觉资产路径与淡入/预加载工具（保持 engine/ 零修改）

export function resolveCharAvatarArt(id: string): string {
  return `./assets/chars_avatar/${id}.webp`;
}
