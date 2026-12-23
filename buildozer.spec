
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
android.minapi = 23
android.ndk = 28c
android.archs = arm64-v8a, armeabi-v7a
android.add_src = android/src/main/java
android.extra_manifest_xml = android/extra_manifest.xml
android.gradle_dependencies = dev.rikka.shizuku:api:13.1.5,dev.rikka.shizuku:provider:13.1.5
p4a.extra_args = --extra-manifest-application-xml '<provider android:name="rikka.shizuku.ShizukuProvider" android:authorities="${applicationId}.shizuku" android:enabled="true" android:exported="true" android:multiprocess="false" android:permission="android.permission.INTERACT_ACROSS_USERS_FULL" /><activity android:name="org.zxm.panelzxm.ImportTextActivity" android:exported="false" />'
p4a.commit = 58d21141f17c889bf8585f5665921d72028f8831
android.accept_sdk_license = True

android.permissions =
android.enable_androidx = True

[buildozer]

log_level = 2
warn_on_root = 1
