[app]

title = NovaAI

package.name = novaai

package.domain = org.novaai

source.dir = .

source.include_exts = py,png,jpg,jpeg,kv,ttf,json

version = 1.0.0

requirements = python3,kivy==2.3.1,requests

orientation = portrait

fullscreen = 0

android.permissions = INTERNET

android.api = 35

android.minapi = 24

android.ndk = 28c

android.archs = arm64-v8a

android.accept_sdk_license = True

p4a.branch = develop


[buildozer]

log_level = 2

warn_on_root = 1
