
[app]

title = PANEL ZXM PREMIUM
package.name = panelzxm
package.domain = org.zxm

source.dir = .
source.include_exts = py,kv,png,jpg,jpeg,json,txt,atlas

version = 1.0

requirements = python3,kivy

orientation = portrait
fullscreen = 0

android.api = 34
android.minapi = 23
android.ndk = 25b
android.archs = arm64-v8a, armeabi-v7a

android.permissions = INTERNET, WAKE_LOCK

[buildozer]

log_level = 2
warn_on_root = 1
