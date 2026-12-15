device="${DEVICE:-device}"
# device="192.168.162.29"
# device="10.34.212.197"
# device="10.34.212.189"
# device="10.34.212.177"
# device=10.34.212.188
# device="192.168.255.136"
name="ru.sashikknox.hl2"
steps=" $@ " 
port=22
ARCHS="${ARCHS:-aarch64}"
all_arch="${ARCHS:-armv7hl aarch64 x86_64}"
binary="${BINARY:-quake3e/build/aarch64/quake3e.aarch64}"
arch="aarch64"


sfdk=$HOME/AuroraOS/bin/sfdk
target="AuroraOS-5.1.3.85-MB2"

key=$HOME/Projects/aurora_keystore/ru.sashikknox-key.pem
cert=$HOME/Projects/aurora_keystore/ru.sashikknox-cert.pem
PASS=${PASS:-}

if [ "X$PASS" == "X" ]; then 
    echo "Use regular keys:"
    key=$HOME/AuroraOS/package-signing/regular_key.pem
    cert=$HOME/AuroraOS/package-signing/regular_cert.pem
else
    NOBUMP=1
fi

function mb2() {
    $sfdk -c target=${target}-${1} $2
}

function sb2() {
    $sfdk engine exec sb2 -t ${target}-${arch}.default ${@}
}

# Release: N -> N+1 in the spec, so the new package installs as an update
function bump_release() {
    local spec
    spec=$(ls rpm/*.spec | head -n1)
    local rel
    rel=$(sed -n 's/^Release:[ [:space:]]*\([0-9]\+\).*/\1/p' "$spec")
    if [ -z "$rel" ]; then
        echo "No numeric Release in $spec" >&2
        return 1
    fi
    sed -i "s/^\(Release:[[:space:]]*\)[0-9]\+/\1$((rel + 1))/" "$spec"
    echo "Release: $rel -> $((rel + 1)) ($spec)"
}

if [[ "$steps" == "  " ]]; then
    steps=" rpm sign "
fi

if [[ "$steps" == *" rpm "* ]]; then
    if [[ "$NOBUMP" != "1" ]]; then
        bump_release || exit 1
    fi
    for arch in $all_arch; do
        mb2 $arch build-init
        mb2 $arch prepare
        mb2 $arch build
    done
fi

if [[ "$steps" == *" sign "* ]]; then
    pushd RPMS
    for arch in $all_arch; do 
        file=`ls -t|grep $arch|head -n1`
        echo "Sign $file"
        echo $PASS|sb2 rpmsign-external sign -c ${cert} -k ${key} $file
    done
    popd
fi

if [[ "$steps" == *" validate "* ]]; then
    pushd RPMS
    for arch in $all_arch; do 
        file=`ls|grep $arch`
        sb2 rpm-validator validate -p regular $file
    done
    popd
fi

if [[ "$steps" == *" deploy "* ]]; then
    pushd RPMS
    for arch in $ARCHS; do 
        file=`ls -t|grep ${arch}|head -n1`
        rsync -e "ssh -p ${port}" -zavP ${file} defaultuser@${device}:Downloads/
        # ssh -p ${port} defaultuser@${device} gdbus call -y -d ru.omp.APM -o /ru/omp/APM -m ru.omp.APM.Remove "${name}"  {}
        ssh -p ${port} defaultuser@${device} "gdbus call -y -d ru.omp.APM -o /ru/omp/APM -m ru.omp.APM.Install '/home/defaultuser/Downloads/${file}' '{\"ShowPrompt\": <false>}'"
    done
    popd
fi

if [[ "$steps" == *" bin "* ]]; then
    binpath="$binary"
    rsync -e "ssh -p ${port}" -zavP ${binpath} root@${device}:/opt/quake3/
    ssh -p $port root@${device} "evmctl ima_sign --hashalgo md_gost12_256  --key /opt/regular_key.pem --keyid-from-cert /opt/regular_cert.pem /opt/quake3/quake3e.aarch64"
fi
