# Zorin Wallpaper Accent

Automatically sample the dominant hue of the GNOME desktop wallpaper and use it to recolour the Zorin desktop theme.

## 中文说明

监听 GNOME 桌面壁纸变化，提取壁纸的主色调，并自动切换或生成匹配的 Zorin 桌面主题。

**当前支持范围：** Zorin OS、GNOME Shell，以及系统自带的 Zorin GTK 和图标主题。取色监听使用 GNOME 设置，但主题生成目前依赖 Zorin 的红色和黄色主题作为参照，因此此版本不能直接用于其他 GNOME 发行版。

功能包括：

- 壁纸更换后自动取色；深色和浅色主题分别生成。
- 只有壁纸色相与某个 Zorin 内置颜色相差不超过 1.5° 时才复用内置颜色，否则使用壁纸取出的颜色生成主题。
- 近似黑白灰的壁纸使用 Zorin 灰色主题。
- 同步更改 GTK、GNOME Shell、图标，以及 Zorin 日夜自动切换所用的主题名。
- 生成文件仅写入用户目录，不改动 `/usr` 下的系统主题。

### 安装

```bash
sudo apt install python3-gi python3-pil
git clone https://github.com/yhao1029/zorin-wallpaper-accent.git
cd zorin-wallpaper-accent
./scripts/install.sh
```

安装脚本会复制程序并启用用户级 systemd 服务，不需要 root 权限（依赖包安装除外）。查看状态和日志：

```bash
systemctl --user status zorin-wallpaper-accent.service
journalctl --user -u zorin-wallpaper-accent.service -f
```

### 卸载

```bash
./scripts/uninstall.sh
```

卸载会停止并移除服务和程序文件，但会保留已生成主题，避免误删仍在使用的外观文件。之后可在「Zorin 外观」中选择一个颜色恢复内置主题。确认不用生成主题时，可手动清理：

```bash
rm -rf ~/.themes/ZorinWallpaper* ~/.local/share/icons/ZorinWallpaper*
```

### GNOME 扩展商店

此仓库是 Python 用户服务，不是 GNOME Shell 扩展包，不能直接上传到 extensions.gnome.org。若要上架，需要另行编写 JavaScript Shell 扩展，并移植取色和主题生成逻辑，同时维护 GNOME 版本兼容性。

**Current scope:** Zorin OS with GNOME Shell and the stock Zorin GTK/icon theme files. The wallpaper watcher uses GNOME settings, but theme generation currently depends on Zorin's Red and Yellow themes as reference palettes. Other GNOME distributions are not supported by this release.

## What it does

- Watches GNOME's light and dark wallpaper settings and updates after a wallpaper change.
- Samples the dominant colourful hue from the image.
- Reuses a built-in Zorin colour only when its accent hue matches within 1.5 degrees. Otherwise, generates matching light and dark GTK, Shell, and icon themes in the user's home directory.
- Uses Zorin Grey for nearly monochrome wallpapers.
- Updates Zorin's scheduled day/night theme names as well as the current theme.
- Does not write to `/usr`; generated themes are stored under `~/.themes` and `~/.local/share/icons`.

## Requirements

- Zorin OS with GNOME Shell and the Zorin Red/Yellow theme files installed.
- Python 3, PyGObject (`gi`), Pillow, and `gtk-update-icon-cache` (the last is optional).
- A graphical GNOME session with the Zorin appearance schemas available.

On Ubuntu/Zorin, the Python modules are usually provided by `python3-gi` and `python3-pil`.

## Install

```bash
git clone https://github.com/yhao1029/zorin-wallpaper-accent.git
cd zorin-wallpaper-accent
./scripts/install.sh
```

The installer copies the watcher to `~/.local/share/zorin-wallpaper-accent` and enables a user systemd service for the graphical session. No root access is needed.

Check the service and its log:

```bash
systemctl --user status zorin-wallpaper-accent.service
journalctl --user -u zorin-wallpaper-accent.service -f
```

## Uninstall

```bash
./scripts/uninstall.sh
```

This stops and removes the user service and watcher files. Generated `ZorinWallpaper*` themes are kept so they can still be selected manually. Remove them only if you no longer need them:

```bash
rm -rf ~/.themes/ZorinWallpaper* ~/.local/share/icons/ZorinWallpaper*
```

After uninstalling, select a colour in Zorin Appearance to restore a stock theme.

## Manual one-shot run

```bash
python3 -I src/wallpaper_accent.py --once
```

To sample a specific image without installing the service:

```bash
python3 -I src/wallpaper_accent.py --once /path/to/wallpaper.jpg
```

## GNOME Extensions website

This repository contains a Python user service, not a GNOME Shell extension package. It cannot be uploaded to extensions.gnome.org as-is. A separate JavaScript Shell extension would be needed for that store, with a port of theme generation and compatibility work for supported GNOME Shell releases. The store reviews submitted code, so a submission also requires ongoing maintenance.

## License

MIT. See [LICENSE](LICENSE).
