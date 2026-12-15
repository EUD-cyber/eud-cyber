#!/system/bin/sh
# Installed into the new VM's own data partition by the disk builder.
LOG=/data/local/cyberlab/bootstrap.log
exec >> "$LOG" 2>&1
echo 'CyberLab Android bootstrap starting'

# Remote screen/input is supplied by the hypervisor VNC proxy on OOBM.
# No network ADB listener is needed for either provisioning or student access.
settings put global adb_enabled 0
setprop persist.adb.tcp.port -1
setprop service.adb.tcp.port -1
setprop persist.sys.usb.config none
setprop sys.usb.config none
stop adbd

if [ ! -f /data/local/cyberlab/configured ]; then
    settings put global device_provisioned 1
    settings put secure user_setup_complete 1
    settings put secure show_ime_with_hard_keyboard 1
    settings put system screen_off_timeout 2147483647
    svc power stayon true
    locksettings set-disabled true || exit 1
    HOME_COMPONENT=$(cmd package resolve-activity --brief -a android.intent.action.MAIN -c android.intent.category.HOME -p com.android.launcher3 | tail -n 1)
    case "$HOME_COMPONENT" in
        com.android.launcher3/*)
            cmd package set-home-activity --user 0 "$HOME_COMPONENT" || exit 1
            am start -a android.intent.action.MAIN -c android.intent.category.HOME || exit 1
            ;;
        *) echo 'Launcher3 could not be resolved'; exit 1 ;;
    esac
    touch /data/local/cyberlab/configured
fi

if [ "$(cmd lock_settings get-disabled)" = true ]; then
    wm dismiss-keyguard
fi

if ! ip -4 addr show dev eth1 | grep -q '172.20.0.40/24'; then
    echo 'OOBM static configuration is missing'; exit 1
fi
setprop sys.cyberlab.ready 1
echo 'CYBERLAB_ANDROID_READY'
# Only the Proxmox administrator/installer has access to this serial socket.
start console
