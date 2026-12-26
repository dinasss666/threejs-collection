# Three.js 场景集 · 可以走进去的动画世界

把喜欢的动画与故事，做成能亲手推门进去的 Three.js 场景。每个作品都是一个**单文件 HTML**：three.js、贴图、模型与音频全部内嵌，不依赖任何 CDN，离线也能直接打开。

首页是一面**实时缩略图墙**：六个作品以 iframe 同屏真实运行，各自缓慢转动、互不干扰，点任意一张进入完整场景。

**在线浏览**：<https://dinasss666.github.io/threejs-collection/>

[![实时缩略图墙 · 六个场景同屏各自运行](docs/preview.webp)](https://dinasss666.github.io/threejs-collection/)

## 作品目录

| # | 场景 | 灵感 / 主题 | 日期 | 进入 |
|---|------|-------------|------|------|
| 01 | The Other Garden | 鬼妈妈 | 2026-11-22 | [works/the-other-garden/](works/the-other-garden/) |
| 02 | 维也纳平安夜 | 胡桃夹子 | 2026-11-29 | [works/nutcracker-vienna/](works/nutcracker-vienna/) |
| 03 | 草坡漫游 | 哈尔的移动城堡 | 2026-12-06 | [works/howls-moving-castle/](works/howls-moving-castle/) |
| 04 | 红心城堡 | 爱丽丝梦游仙境 | 2026-12-12 | [works/alice-heart-castle/](works/alice-heart-castle/) |
| 05 | 狼堡奇遇 | 喜羊羊与灰太狼 | 2026-12-20 | [works/wolf-castle/](works/wolf-castle/) |
| 06 | 奥菲莉娅阁楼 | 星期三 | 2026-12-27 | [works/wednesday-ophelia-attic/](works/wednesday-ophelia-attic/) |

## 仓库结构

```
.
├── index.html              # 合集首页（由 scripts/build_gallery.py 生成，请勿手改）
├── projects.json           # 作品清单：标题、简介、日期、标签、主题色
├── scripts/
│   ├── build_gallery.py    # 读 projects.json → 生成 index.html
│   └── gallery_template.html
├── docs/
│   └── preview.webp        # README 顶部循环动图：实时缩略图墙同屏各自转动
└── works/
    └── <id>/
        ├── index.html      # 作品本体（单文件，含 three.js 与全部素材）
        └── cover.webp      # 首页卡片封面（16:10，1200×750）
```

## 新增一个作品

1. 新建目录 `works/<id>/`（`id` 用小写字母、数字、短横线，如 `my-new-scene`）。
2. 把单文件场景放成 `works/<id>/index.html`。
3. 放一张 `works/<id>/cover.webp` 封面（建议 1200×750，16:10），同时用作缩略图加载前的占位图。
4. 在 `projects.json` 的 `works` 数组里加一条：

   ```json
   {
     "id": "my-new-scene",
     "kicker": "灵感或系列名",
     "title": "场景标题",
     "titleEn": "English Title",
     "desc": "一两句话介绍这个场景里能做什么、看到什么。",
     "tags": ["标签一", "标签二"],
     "date": "2026-12-30",
     "accent": "#e6905f"
   }
   ```

5. 如果新场景自带 HUD / 标题栏，在 `scripts/build_gallery.py` 的 `HIDE_SELECTORS` 里补一条它的隐藏选择器（缩略图里会隐藏这些元素；不补也能跑，只是界面元素会出现在小窗口里）。
6. 重新生成首页并提交：

   ```bash
   python scripts/build_gallery.py
   git add -A && git commit -m "add: my-new-scene" && git push
   ```

推送后 GitHub Pages 会自动重新部署，首页排序按 `date` 由早到晚（最早的编为 01）。

本地预览（首页会读取相对路径的封面，建议起一个静态服务器）：

```bash
python -m http.server 8080
# 打开 http://localhost:8080/
```

## 技术说明

- 六个作品均为**单文件、零外部请求**的 three.js 场景（three.js r174 内联，素材以 base64 内嵌），直接双击 `works/<id>/index.html` 也能离线运行。
- 渲染要求：支持 WebGL 2 的现代浏览器（桌面端 Chrome / Edge / Safari / Firefox）；部分场景支持移动端触屏漫游。
- 首页为纯静态 HTML/CSS/JS，无框架、无外部字体与脚本。每个缩略图是直接嵌入的 `works/<id>/index.html`（iframe），加载后隐藏其界面元素并注入脚本让相机缓慢往返转动；各场景各自独立渲染、互不干扰。六个场景合计约 88 MB，首次打开会依次加载，未就绪时显示封面占位。
- 单文件作品较大（1.6 MB – 28.9 MB），仓库总体积约 88 MB。新增作品请留意 GitHub 单文件 100 MB 上限。

## 声明

所有场景均为个人学习与练习作品，以动画、电影与童话为灵感进行三维重建；其中的角色、名称与设定版权归原作者及版权方所有，本站不作任何商业用途。
