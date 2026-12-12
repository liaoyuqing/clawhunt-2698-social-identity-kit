# design/ 源文件说明

- 14 个 SVG，文件名即交付尺寸（如 banner-1584x396.svg）。
- 所有文字已转为轮廓路径：文件内没有 text 元素，也不依赖任何字体，因此在没有中文字体的机器上渲染结果一致。
- 颜色只出现在具体元素上，改色请改 brand/tokens.json，或用环境变量 KIT_PRIMARY / KIT_SECONDARY / KIT_ACCENT 覆盖后重跑 scripts/build_all.py。
- 画布与 viewBox 一致，单位为像素；Illustrator、Figma、Inkscape 可直接打开编辑。
- 需要新的汉字轮廓时，用 scripts/extract_glyphs.py 从本机字体重新提取（KIT_FONT 指定字体路径），再重跑构建。
- 这些文件由 kit/layout.py 生成，手改会在下次构建时被覆盖；需要长期修改请改 tokens 或 layout。
