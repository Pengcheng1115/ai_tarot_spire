# 任务：零成本美术清理 + 打包体积瘦身（不生图、不花钱）

项目目录：C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire
先读：项目状态.md、用户要求清单.md、美术规范.md

注意：另一个对话正在并行做数值平衡。本任务**不要改** data/、src/engine/（combat.ts、run.ts、bot.ts 等）、scripts/、sim 报告、卡牌设计表.md、玩法规则书.md。

## 要做的
1. chars_cutout/*.webp 共 8 张角色立绘：去掉外围深蓝/黑色椭圆底晕和游离碎点（deepseek.webp 下半身最明显）。只做抠图后处理，不重新生图。先备份原图。
2. 打包瘦身：把 public/assets/cards_v5_test/、public/assets/cards_v5_43/、cards/_arcana_*.webp（8 张孤儿文件）移出 public 目录，移到 美术母版/_archive_build_cleanup/ 下保留，不要直接删除。移动前先全局搜代码引用：
   - 有引用的（比如 ?v5test 测试入口），确认是测试用途后再把对应引用去掉；正式游戏用到的文件不要动
   - 移完后确认游戏里没有任何图片 404
3. 结束时跑 npm run validate、npm run build、python tools/verify_production_193.py，全部通过；用实机截图确认左侧 8 个立绘干净、无黑晕。build 前确认没有另一个对话正在 build。

## 交付
- 8 张立绘前后对比图
- dist 体积前后对比（MB）、移走了哪些文件
- 做完停下等我，不要继续做别的
