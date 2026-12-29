# What drawblood's AppImage is built in: old enough for its result to run elsewhere, new enough for Blood.
FROM ubuntu:24.04
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    ca-certificates curl unzip file patchelf clang-19 lld-19 pkg-config git xvfb squashfs-tools desktop-file-utils shared-mime-info zsync \
    libpipewire-0.3-dev libasound2-dev libx11-dev libxcb1-dev libxcb-randr0-dev libxkbcommon-dev libwayland-dev wayland-protocols \
    libharfbuzz-dev libfontconfig-dev libfreetype-dev libvulkan1 mesa-vulkan-drivers fonts-dejavu-core \
    && for t in clang clang++ ld.lld llvm-ar; do if [ -e /usr/lib/llvm-19/bin/$t ]; then ln -s /usr/lib/llvm-19/bin/$t /usr/local/bin/$t; fi; done \
    && rm -rf /var/lib/apt/lists/*
# Blood only looks for wgpu-native among the system's libraries. With the static one alone, it ends up
# inside the program.
# Each download is checked against what it was when this was written.
RUN set -eux; get() { curl -fsSL "$1" -o "$2"; echo "$3  $2" | sha256sum -c -; }; \
    get https://github.com/anomalyco/blood/releases/download/v0.0.26/blood-0.0.26-linux-x86_64.tar.gz /tmp/blood.tgz 48d8559540831112ae35d5699db990eec5176566eee8e3ac29505fd34e62c1e6; \
    mkdir -p /opt/blood; tar xzf /tmp/blood.tgz -C /opt/blood; \
    get https://github.com/gfx-rs/wgpu-native/releases/download/v29.0.1.1/wgpu-linux-x86_64-release.zip /tmp/wgpu.zip 95a4d90c071005a98d03eab348beaa6b07e16eb00d1dcdb9f8348f75eb97ec5a; \
    unzip -q /tmp/wgpu.zip -d /opt/wgpu; \
    get https://github.com/AppImage/appimagetool/releases/download/1.9.1/appimagetool-x86_64.AppImage /opt/appimagetool ed4ce84f0d9caff66f50bcca6ff6f35aae54ce8135408b3fa33abfc3cb384eb0; \
    get https://github.com/AppImage/type2-runtime/releases/download/20251108/runtime-x86_64 /opt/runtime 2fca8b443c92510f1483a883f60061ad09b46b978b2631c807cd873a47ec260d; \
    for l in "APACHE a6cba85bc92e0cff7a450b1d873c0eaa2e9fc96bf472df0247a26bec77bf3ff9" "MIT c7fea58d1cfe49634cd92e54fc10a9d871f4b275321a4cd8c09e449122caaeb4"; do \
        get "https://raw.githubusercontent.com/gfx-rs/wgpu-native/v29.0.1.1/LICENSE.${l% *}" "/opt/wgpu/LICENSE.${l% *}" "${l#* }"; done; \
    cp -r /opt/wgpu/include/webgpu /usr/include/; cp /opt/wgpu/lib/libwgpu_native.a /usr/lib/x86_64-linux-gnu/; \
    chmod +x /opt/appimagetool; rm /tmp/blood.tgz /tmp/wgpu.zip
