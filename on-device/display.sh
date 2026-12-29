#!/bin/sh

export TZ="GMT0BST,M3.5.0/1,M10.5.0"

USER="kevinpearce"
REPO="kindle-jailbreak"
URL="https://github.com/${USER}/${REPO}/releases/download/latest/display.png"
IMG="/tmp/display.png"
DOWNLOAD="/tmp/display.png.tmp"
LOG="/mnt/us/debug.log"

sleep 45
echo "=== Boot $(date) ===" >> "$LOG"

# Stop Amazon UI & power daemon so screensavers never overwrite the display
/etc/init.d/framework stop
/etc/init.d/powerd stop

while true; do
    echo "Woke at $(date)" >> "$LOG"

    # 1. Enable Wi-Fi and wait up to 20s for connection
    lipc-set-prop com.lab126.wifid enable 1
    WAIT=0
    while [ $WAIT -lt 20 ]; do
        if ip route | grep -q default; then
            break
        fi
        sleep 1
        WAIT=$((WAIT + 1))
    done

    # 2. Update system clock & sync hardware RTC clock
    if ntpdate -s pool.ntp.org >> "$LOG" 2>&1; then
        hwclock -w >> "$LOG" 2>&1
    fi

    # 3. Pull image from GitHub and draw to screen
    if /mnt/us/usbnet/bin/curl -f -L -s \
        -H "Cache-Control: no-cache" \
        -H "Pragma: no-cache" \
        "${URL}?refresh=$(date +%s)" \
        -o "$DOWNLOAD" >> "$LOG" 2>&1 && [ -s "$DOWNLOAD" ] && mv "$DOWNLOAD" "$IMG"; then
        eips -c
        eips -g "$IMG"
        echo "Image downloaded ($(wc -c < "$IMG") bytes) and drawn at $(date)" >> "$LOG"
    else
        rm -f "$DOWNLOAD"
        echo "Image download or install failed at $(date)" >> "$LOG"
    fi

    # 4. Check battery level & warn if <= 10%
    BAT=$(gasgauge-info -s | tr -d '%')
    echo "Battery: ${BAT}%" >> "$LOG"
    if [ -n "$BAT" ] && [ "$BAT" -le 10 ]; then
        eips 2 38 "LOW BATTERY: ${BAT}% - PLEASE CHARGE"
    fi

    # 5. Disable Wi-Fi and wait 3s for radio to power down
    lipc-set-prop com.lab126.wifid enable 0
    sleep 3

    # 6. Calculate exact seconds until next London 00:00, 06:00, 09:00, 12:00, 15:00, or 18:00
    HOUR=$(date +%H | sed 's/^0//')
    MIN=$(date +%M | sed 's/^0//')
    SEC=$(date +%S | sed 's/^0//')
    [ -z "$HOUR" ] && HOUR=0
    [ -z "$MIN" ] && MIN=0
    [ -z "$SEC" ] && SEC=0

    MIN_OF_DAY=$(( (HOUR * 60) + MIN ))

    TARGET_MIN=1440
    for T in 360 540 720 900 1080 1440; do
        if [ $MIN_OF_DAY -lt $T ]; then
            TARGET_MIN=$T
            break
        fi
    done

    SLEEP_SEC=$(( ((TARGET_MIN - MIN_OF_DAY) * 60) - SEC ))
    [ $SLEEP_SEC -lt 60 ] && SLEEP_SEC=60

    WAKE_EPOCH=$(( $(date +%s) + SLEEP_SEC ))
    echo "Sleeping ${SLEEP_SEC}s until $(date -d @$WAKE_EPOCH 2>/dev/null || echo $WAKE_EPOCH)" >> "$LOG"

    # 7. Set hardware RTC wake alarm directly via sysfs and suspend to RAM
    echo 0 > /sys/class/rtc/rtc0/wakealarm 2>> "$LOG"
    echo "Cleared RTC wake alarm (status $?) at $(date)" >> "$LOG"
    echo "$WAKE_EPOCH" > /sys/class/rtc/rtc0/wakealarm 2>> "$LOG"
    echo "Set RTC wake alarm to $WAKE_EPOCH (status $?) at $(date)" >> "$LOG"
    ALARM_READBACK=$(cat /sys/class/rtc/rtc0/wakealarm 2>> "$LOG")
    echo "RTC wake alarm readback: '$ALARM_READBACK' at $(date)" >> "$LOG"
    echo "Entering suspend at $(date)" >> "$LOG"
    echo mem > /sys/power/state 2>> "$LOG"
    echo "Suspend command returned (status $?) at $(date)" >> "$LOG"

    # Cooldown buffer after waking up
    sleep 5
done
EOF
