# 验收判据矩阵

订单 2698 的四条验收标准逐条拆成可执行判据，判据由 kit/verify.py 实现，运行 scripts/verify.py 即写 docs/checks/verify.log。
共 33 条，全部通过才算交付；任何一条失败，脚本以退出码 1 结束。

## AC1 头像 40x40 可辨认（附测试截图）

| 判据 | 说明 | 证据 |
| --- | --- | --- |
| AC1-masters | 圆/方母版均 1024x1024 | out/avatar-*-1024.png |
| AC1-40px | 40x40 实测图与矢量直出图尺寸精确 | out/avatar-*-40.png |
| AC1-contrast | 印章字与盘面对比度不低于 4.5:1 | 实测 10.53:1 |
| AC1-glyph-height | 40 px 下印章墨迹高度不低于 18 px | 实测 23.7 px |
| AC1-crisp | 40 px 图中设计色占比不低于 0.55 | 实测 0.598 |
| AC1-fidelity | 下采样与矢量直出平均差不高于 10 | 实测 5.15 / 5.83 |
| AC1-crop-safe | 圆盘四角为背景、方版满版、字在 0.90 半径内 | 实测 87.3% 半径 |
| AC1-evidence | 测试截图 1360x640 | docs/checks/render/avatar-40-evidence.png |

## AC2 横幅四种尺寸并以尺寸命名

| 判据 | 说明 |
| --- | --- |
| AC2-sizes | 1584x396 / 1500x500 / 1200x675 / 900x383 齐全且像素精确 |
| AC2-vector | 横幅 SVG 无位图、无 base64、无 text 元素 |
| AC2-no-platform | 文件名不含任何平台名 |
| AC2-key-visual | 四张横幅逐字命中印章字与品牌字轮廓（15 条轮廓 x 4） |

## AC3 六封面风格统一、图标矢量

| 判据 | 说明 |
| --- | --- |
| AC3-six | 六个封面齐全，均 512x512 |
| AC3-vector-icons | 图标为描边路径，无位图与 text 元素 |
| AC3-uniform | 同底色、同圆环半径、同一段弧几何 |
| AC3-labels | 六个主题文字轮廓与标签逐一对应且互不相同 |
| AC3-sheet | 封面接触表 760x580 |

## AC4 简介三档字数与内容限制

| 判据 | 说明 |
| --- | --- |
| AC4-limits | 上限 30/70/150，实测 26/52/103 |
| AC4-no-contact | 无手机号、邮箱、网址、即时通讯号 |
| AC4-brand | 无真实公司名，使用虚构品牌名 |
| AC4-channel | 联系方式统一为「通过会员端联系管家」 |
| AC4-tone | 语气指南至少三条原则（docs/tone-of-voice.md） |

## 交付物与卫生

| 判据 | 说明 |
| --- | --- |
| DLV-signature | 签名档 900x300，含照片示意位与示例字段 |
| DLV-frame | 头像框 1024 透明底，中心透明、外环不透明 |
| DLV-sources | 14 个可编辑 SVG 可解析、viewBox 正确、无 text 元素 |
| DLV-previews | 至少 16 张导出图，preview.html 引用全部横幅与封面 |
| HYG-secrets | 无令牌、私钥、云凭据字面量 |
| HYG-env-config | 可配置项只从环境变量读取 |
| HYG-no-abs-path | 无用户目录绝对路径 |
| HYG-no-sha40 | 无 40 位长 sha |
| HYG-no-entities | 无 HTML 实体 |
| HYG-no-banned-words | 无临时性禁词 |
| HYG-readme | README 含依赖、运行、测试与 AC 章节 |
