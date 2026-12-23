
[app]

title = PANEL ZXM PREMIUM
package.name = panelzxm
package.domain = org.zxm

source.dir = .
source.include_exts = py,kv,png,jpg,jpeg,json,txt,atlas,java,xml
source.exclude_dirs = .git,.github,tests

version = 1.0

requirements = python3,kivy

orientation = portrait
fullscreen = 0

android.api = 34
android.minapi = 26
android.ndk_api = 26
android.ndk = 25b
android.archs = arm64-v8a, armeabi-v7a
android.add_src = android/src/main/java
android.extra_manifest_xml = android/extra_manifest.xml
android.gradle_dependencies = dev.rikka.shizuku:api:12.1.0,dev.rikka.shizuku:provider:12.1.0,androidx.annotation:annotation:1.8.2
p4a.commit = f47fed606157bde6d1e82d58bfde339efdc3a65b
android.accept_sdk_license = True

android.permissions =
android.enable_androidx = True

[buildozer]

log_level = 2
warn_on_root = 1
