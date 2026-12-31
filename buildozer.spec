[app]

title = MAXX VILLAIN
package.name = maxxvillain
package.domain = org.maxx

source.dir = .
source.include_exts = py,json,png,jpg,kv,atlas

version = 1.0

requirements = python3,kivy,requests,plyer,certifi
orientation = portrait
fullscreen = 0

android.permissions = INTERNET

android.api = 35
android.minapi = 24
android.archs = arm64-v8a

p4a.branch = develop
[buildozer]
log_level = 2
warn_on_root = 1
