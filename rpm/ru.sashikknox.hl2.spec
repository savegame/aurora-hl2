%define _app_orgname ru.sashikknox
%define _app_appname hl2
%define _app_launcher_name Half-Life 2

Name:       %{_app_orgname}.%{_app_appname}
Summary:    Half-Life 2 (unofficial source-engine port, ToGLES)
Release:    74
Version:    0.1
Group:      Amusements/Games
License:    LicenseRef-NonCommercial
Source0:    %{name}.tar.gz

%define __provides_exclude_from ^%{_datadir}/%{name}/lib/.*\\.so.*$
%define __requires_exclude ^lib(openal|freetype|jpeg|steam_api|tier0|togl|vstdlib|SDL2).*\\.so.*$

BuildRequires: python3-base
BuildRequires: rsync
BuildRequires: patchelf
BuildRequires: pkgconfig(sdl2)
BuildRequires: pkgconfig(dbus-1)
BuildRequires: pkgconfig(wayland-client)
BuildRequires: pkgconfig(wayland-cursor)
BuildRequires: pkgconfig(wayland-egl)
BuildRequires: pkgconfig(wayland-protocols)
BuildRequires: pkgconfig(wayland-scanner)
BuildRequires: pkgconfig(xkbcommon)
BuildRequires: pkgconfig(vulkan)
BuildRequires: cmake
BuildRequires: ninja
BuildRequires: pkgconfig(egl)
BuildRequires: pkgconfig(glesv2)
BuildRequires: pkgconfig(libpulse)
BuildRequires: pkgconfig(fontconfig)
BuildRequires: pkgconfig(freetype2)
BuildRequires: pkgconfig(libcurl)
BuildRequires: pkgconfig(libjpeg)
BuildRequires: pkgconfig(libpng)
BuildRequires: pkgconfig(zlib)
BuildRequires: pkgconfig(openal)
BuildRequires: bzip2-devel

%description
Unofficial, non-commercial Half-Life 2 port running on the source-engine
fork (nillerusr) with the ToGLES / OpenGL ES 3 renderer.
Game data (hl2/, platform/ from a legal Steam copy) is NOT included;
the launcher expects it under the user's data directory.

%prep
%setup -q -n %{name}-%{version}
# sfdk собирает in-tree (rpmbuild --build-in-place): исходники — submodule
# source-engine в корне репозитория; %setup здесь штатный элемент шаблона.

%build
# libsdl (форк savegame/SDL с фиксами под ОС Аврора; содержимое не править)
d=$(pwd)
while [ ! -d "$d/source-engine" ] && [ "$d" != / ]; do d=$(dirname "$d"); done
ROOT=$d
cmake \
    -G Ninja \
    -DCMAKE_MAKE_PROGRAM=/usr/bin/ninja \
    -B"$ROOT/build/%{_arch}/libsdl" \
    -DCMAKE_BUILD_TYPE=Release \
    -DSDL_PULSEAUDIO=ON \
    -DSDL_RPATH=OFF \
    -DSDL_AUDIO=ON \
    -DSDL_STATIC=OFF \
    -DSDL_WAYLAND=ON \
    -DSDL_X11=OFF \
    -DSDL_WAYLAND_LIBDECOR=OFF \
    "$ROOT/libsdl"
cmake --build "$ROOT/build/%{_arch}/libsdl" -j`nproc`
pushd "$ROOT/build/%{_arch}/libsdl"
rsync -avP include-config-release/SDL2/* include/SDL2/
rsync -avP *.so* lib/
popd

# Корень репозитория — первый родительский каталог с source-engine
d=$(pwd)
while [ ! -d "$d/source-engine" ] && [ "$d" != / ]; do d=$(dirname "$d"); done
ROOT=$d
SRC=$ROOT/source-engine
mkdir -p "$ROOT/build/%{_arch}" "$ROOT/build/pybin"
ln -sf /usr/bin/python3 "$ROOT/build/pybin/python"
export PATH="$ROOT/build/pybin:$PATH"
export WAF_NO_PREFORK=1
export CFLAGS="${CFLAGS:-} -DEGL_NO_X11 -DHL2_AURORA=1"
export CXXFLAGS="${CXXFLAGS:-} -DEGL_NO_X11 -DHL2_AURORA=1"
%ifarch x86_64
# Hide glibc's libmvec declarations while retaining Waf's compiler optimizations.
export CFLAGS="$CFLAGS -U__FAST_MATH__"
export CXXFLAGS="$CXXFLAGS -U__FAST_MATH__"
%endif
cd "$SRC" || exit 1
python3 ./waf configure -T release --disable-warns --togles --skip-sdl2-sanity-check \
    --out="$ROOT/build/%{_arch}/engine"
python3 ./waf build -j2

# C launcher wrapper (главный ELF-бинарь пакета)
gcc -O2 -fPIE -pie -o "$ROOT/build/%{_arch}/hl2-wrapper" "$ROOT/launcher.c" \
    -DHL2_SHARE_DIR=\"%{_datadir}/%{name}\" \
    -DHL2_LIBEXEC_DIR=\"%{_libexecdir}/%{name}\" \
    -DHL2_SYSTEM_LIBDIR=\"%{_libdir}\"

%install
d=$(pwd)
while [ ! -d "$d/source-engine" ] && [ "$d" != / ]; do d=$(dirname "$d"); done
ROOT=$d
BUILD_DIR="$ROOT/build/%{_arch}/engine"

# bundled SDL2 (savegame/SDL)
install -D -s $ROOT/build/%{_arch}/libsdl/lib/libSDL2-2.0.so* -t %{buildroot}%{_datadir}/%{name}/lib/

# engine modules (библиотеки, не исполняемые файлы)
install -d %{buildroot}%{_datadir}/%{name}/lib
find "$BUILD_DIR" -maxdepth 5 -name '*.so' -exec install -m 0755 {} %{buildroot}%{_datadir}/%{name}/lib/ \;
# реальный launcher — в libexec
install -d %{buildroot}%{_libexecdir}/%{name}
install -m 0755 "$BUILD_DIR/launcher_main/hl2_launcher" %{buildroot}%{_libexecdir}/%{name}/hl2_launcher
# бандлинг системных библиотек таргета (валидатор не разрешает прямую линковку —
# docs/rpm_packaging.md, docs/sfdk_build.md); список синхронизирован с __requires_exclude
install -D %{_libdir}/libopenal.so.1* -t %{buildroot}%{_datadir}/%{name}/lib/
install -D %{_libdir}/libfreetype.so.6* -t %{buildroot}%{_datadir}/%{name}/lib/
install -D %{_libdir}/libjpeg.so.62* -t %{buildroot}%{_datadir}/%{name}/lib/

# главный ELF wrapper
install -m 0755 -D "$ROOT/build/%{_arch}/hl2-wrapper" %{buildroot}%{_bindir}/%{name}

# rpath: wrapper и взаимозависимые библиотеки ищут зависимости в share/lib
patchelf --force-rpath --set-rpath %{_datadir}/%{name}/lib %{buildroot}%{_bindir}/%{name}
patchelf --force-rpath --set-rpath %{_datadir}/%{name}/lib %{buildroot}%{_libexecdir}/%{name}/hl2_launcher
for so in %{buildroot}%{_datadir}/%{name}/lib/*.so; do
    patchelf --force-rpath --set-rpath %{_datadir}/%{name}/lib "$so"
done

# desktop
sed "s/__ORGNAME__/%{_app_orgname}/g" "$ROOT/game.desktop.in" > %{name}.desktop
sed -i "s/__APPNAME__/%{_app_appname}/g" %{name}.desktop
sed -i "s/__LAUNCHER_NAME__/%{_app_launcher_name}/g" %{name}.desktop
install -m 0644 -D %{name}.desktop %{buildroot}%{_datadir}/applications/%{name}.desktop

# icons
install -m 0644 -D "$ROOT/icons/86x86/hl2.png"   %{buildroot}%{_datadir}/icons/hicolor/86x86/apps/%{name}.png
install -m 0644 -D "$ROOT/icons/108x108/hl2.png" %{buildroot}%{_datadir}/icons/hicolor/108x108/apps/%{name}.png
install -m 0644 -D "$ROOT/icons/128x128/hl2.png" %{buildroot}%{_datadir}/icons/hicolor/128x128/apps/%{name}.png
install -m 0644 -D "$ROOT/icons/172x172/hl2.png" %{buildroot}%{_datadir}/icons/hicolor/172x172/apps/%{name}.png

%files
%defattr(-,root,root,-)
%{_bindir}/%{name}
%{_libexecdir}/%{name}
%{_datadir}/%{name}
%{_datadir}/applications/%{name}.desktop
%{_datadir}/icons/hicolor/86x86/apps/%{name}.png
%{_datadir}/icons/hicolor/108x108/apps/%{name}.png
%{_datadir}/icons/hicolor/128x128/apps/%{name}.png
%{_datadir}/icons/hicolor/172x172/apps/%{name}.png
