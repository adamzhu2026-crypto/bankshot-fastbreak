# 借位快攻 · BANKSHOT

WindpostCanvas 为 BA-028/270 制作的三对三快攻。红队 4 号越过中线抛传，7 号接球，11 号停下掩护。蓝队 8 号绕到外侧，11 号转身顺下。7 号换手切向篮下，面对 13 号的封堵跃起擦板得分。全片为虚构球场和人物，四镜连续演出，动作时间按每 60 个源步长约一秒编排，成片按每秒 24 帧慢放。

[观看 30 秒成片](07_output/BANKSHOT.mp4)　·　[查看分镜](shotlist.csv)　·　[复核结果](CHECKS.txt)　·　[来源与约定](RIGHTS.md)

![抛传、接球和挡拆的镜头预览](08_preview/SH02_contact.png)

![切入、换手和擦板上篮的镜头预览](08_preview/SH03_contact.png)

## 两种取件方式

- 公开仓库的同一提交包含全部 749 个文件。下载完整仓库或克隆主分支后进入含 `shotlist.csv` 的目录。文件按普通 Git 对象保存，无需安装 Git LFS。
- 站内提供 9 个可单独解压的 ZIP 包。先取 `BANKSHOT-01.zip` 看成片、打开工程并检查清单。需要完整逐帧图时，将 02 至 09 包解压到同一根目录，保留原有子目录。每镜的前后各 90 帧分别装包。02、03 对应 SH01，04、05 对应 SH02，06、07 对应 SH03，08、09 对应 SH04。解压后请用根目录 SHA256SUMS.txt 复核清单中 748 个文件，摘要表本身不列入表内。

## 查看与修改

先看 07_output/BANKSHOT.mp4，全片 30 秒，无声，1280 × 720，24 fps。第 1–720 帧分四镜，每镜 180 帧。08_preview 内每镜有首中尾联系表、7.5 秒的小样及中帧原图。分镜见 shotlist.csv。

1. 在 Blender 4.5.18 LTS 中打开 01_project/BANKSHOT.blend。可保持禁用脚本自动执行。切相机视图，空格播放，材质用 EEVEE 渲染预览查看。单位 METRIC，比例 1。
2. 01 CREW 里面有 RIG_RED04、RIG_RED07、RIG_RED11、RIG_BLUE02、RIG_BLUE08 和 RIG_BLUE13。每人 15 根骨骼，hips 和 spine 带动躯干及四肢。在姿态模式中调整动作，在物体模式中修改球衣、发型、球鞋或面部组件。臂、膝和裤片采用带权重的骨架修改器，手指为独立形面，跟随 grip.L 和 grip.R 整体运动。眨眼、视线和口型由形态键控制。
3. 02 LOAD 中的 BALL | game 带动篮球表皮和缝线，GOAL | east 下面的 RIM | east 是得分篮圈，NET | east 有形变。第 156 帧抛球，209 帧接球，235–344 帧设掩护，第 371 帧换手时球落地。第 524 帧上篮离手，560 帧触板，570 帧到 571 帧之间球心从圈上到圈下。球和手使用独立关键帧，修改持球时请同步移动手、手臂和球。灯光和投影由场景求值。
4. 03 COURT 是篮下油漆区、地板与场线，04 ARENA 可改座椅、看板与窗，06 LIGHT 是球馆照明。07 SHOTS 下四台相机分别绑定到第 1、181、361、541 帧的切点，均可调整位置、旋转、焦距和景深焦点。
5. 第 90、270、450、630 帧按 F12 重渲，与 08_preview 同镜号的 match 图核对。EEVEE 8 采样，Standard，RGB 16 位 PNG，默认路径 //../04_render/SH01/####。从界面渲染其他镜头时请切换到相应 SHxx 目录。

## 可选验证与重建

在项目根目录执行。只核对源工程可省略最后的 -- images。使用 images 模式会检查 14 项并显示 VERIFIED BANKSHOT。只检查工程时跳过第 12 项。NumPy 已随约定版本的 Blender 提供。
```
blender -b --factory-startup --disable-autoexec 01_project/BANKSHOT.blend --python-exit-code 13 -t 3 --python 01_project/verify.py -- images
```

检查 15 个手部和球心的相对位置、9 次运球低点、掩护脚位、绕防和顺下方向。抛传和投篮的自由飞行段按相邻三帧的球心高度差核对重力曲线。球心到板面按球半径 118 毫米检查，球和篮圈按理想球体与圆环检查，另对 12 只手上随手部枢轴移动的掌面、指节和指甲网格做顶点抽样。对手部枢轴距球心 320 毫米以内的帧，与理想球面比较最近距离。未逐三角面检查衣料、网线、指尖和球面，也未检验帧间连续接触。网形变化为关键帧。最终效果仍请逐镜检查。
把 images 分别改为 test-short、test-format、test-cut、test-ball、test-hand、test-ring，在内存中模拟时间轴缩短、位深改变、删除切点、删篮球动画、接球手偏移和篮圈偏位。六组反例应在 01、02、04、06、07、09 项报错，退出码 13，不写回源工程。

在副本中按镜头重渲、编码和重建预览会覆盖副本中的原帧、视频和核对图。编码另需 Python 3 和 FFmpeg 7.1 含 libx264。仅打开工程与渲染时无需另装这两个工具。
```
blender -b --factory-startup --disable-autoexec 01_project/BANKSHOT.blend --python-exit-code 13 --python 01_project/render.py -- 1 720
python 05_edit/encode.py ffmpeg
```

实际执行记录见 CHECKS.txt。建议用副本运行验证脚本。不同设备的采样和边缘颜色可能有细小差别。SHA256SUMS.txt 列文件摘要，RIGHTS.md、CONTRACT-INDEX.md 和 manifest.json 分别对应授权、实物附件和工程清单。
